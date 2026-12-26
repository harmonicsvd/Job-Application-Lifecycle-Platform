
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.database import SessionLocal
from app.models import JobApplication
import os
import asyncio
import threading
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Global scheduler instance
scheduler = AsyncIOScheduler(timezone="Europe/Berlin")

# Sync history (in-memory for now, can move to database later)
sync_history = {
    "last_sync": None,
    "last_sync_status": None,
    "last_sync_message": None,
    "last_sync_error": None,  # Detailed error info
    "last_sync_error_type": None,  # Error type (groq_quota_exceeded, gmail_quota_exceeded, etc.)
    "last_sync_error_subtype": None,  # Error subtype (tpm, tpd, etc.)
    "next_sync": None
}

# User-specific sync status for async sync
user_sync_status = {}  # Key: user_id, Value: status dict

# Per-user sync lock to prevent concurrent syncs (manual + scheduled) for the same user
_active_syncs = {}
_syncs_lock = threading.Lock()


def try_start_user_sync(user_id: int) -> bool:
    """Mark a user's sync as in-progress. Returns False if one is already running."""
    with _syncs_lock:
        if user_id in _active_syncs:
            return False
        _active_syncs[user_id] = True
        return True


def end_user_sync(user_id: int):
    """Clear a user's in-progress sync marker."""
    with _syncs_lock:
        _active_syncs.pop(user_id, None)


def _fetch_job_emails_in_thread(user_id: int, days_back: int, max_results: int, processed_message_ids: set = None):
    """Fetch and analyze emails in a worker thread.

    The Gmail/Groq calls are synchronous and would block the event loop
    for minutes if awaited directly. Uses its own DB session since the
    shared session is not thread-safe.
    """
    from app.database import SessionLocal
    from app.services.email_processor import EmailProcessor

    thread_db = SessionLocal()
    try:
        processor = EmailProcessor(user_id=user_id, db=thread_db)

        def _scan_progress(done: int, total: int, message: str):
            update_user_sync_status(user_id, None, f"{done}/{total}", message)

        return asyncio.run(
            processor.get_job_applications_only(
                days_back=days_back, max_results=max_results, batch_size=10,
                progress_callback=_scan_progress,
                processed_message_ids=processed_message_ids
            )
        )
    finally:
        thread_db.close()


async def scheduled_sync():
    """Scheduled sync job that runs automatically for all users"""
    try:
        logger.info("Starting scheduled sync for all users...")
        sync_history["last_sync_status"] = "running"
        sync_history["last_sync_message"] = "Sync in progress..."
        sync_history["last_sync_error"] = None
        sync_history["last_sync_error_type"] = None
        sync_history["last_sync_error_subtype"] = None

        # Get sync config from environment
        days_back = int(os.getenv("SYNC_DAYS_BACK", "7"))
        max_results = int(os.getenv("SYNC_MAX_RESULTS", "100"))

        # Get all users with Gmail tokens
        from app.models import User, GmailToken
        from app.database import SessionLocal

        db = SessionLocal()
        try:
            # Use explicit join condition since no foreign key is defined
            users_with_tokens = db.query(User).join(
                GmailToken,
                User.id == GmailToken.user_id
            ).all()
            logger.info(f"Found {len(users_with_tokens)} users with Gmail tokens")

            total_emails = 0
            total_applications = 0
            any_quota_hit = False
            env_has_groq_key = bool(os.getenv("GROQ_API_KEY"))

            for user in users_with_tokens:
                # Skip users who can't run analysis: no personal key and no env fallback
                if not env_has_groq_key and not user.encrypted_groq_key:
                    logger.info(f"Skipping user {user.email}: no Groq API key configured")
                    continue
                logger.info(f"Syncing for user: {user.email}")
                if not try_start_user_sync(user.id):
                    logger.info(f"Skipping user {user.email}: sync already in progress")
                    continue
                user_saved_count = 0
                update_user_sync_status(user.id, "processing", f"0/{max_results}", "Starting scheduled sync...")
                try:
                    # Get already processed Gmail message IDs for this user
                    from app.models import JobApplication, ProcessedEmail
                    processed_message_ids = set(
                        row.gmail_message_id for row in
                        db.query(JobApplication.gmail_message_id)
                        .filter(JobApplication.user_id == user.id)
                        .filter(JobApplication.gmail_message_id.isnot(None))
                        .all()
                    ) | set(
                        row.gmail_message_id for row in
                        db.query(ProcessedEmail.gmail_message_id)
                        .filter(ProcessedEmail.user_id == user.id)
                        .all()
                    )
                    logger.info(f"User {user.email}: Found {len(processed_message_ids)} already processed message IDs")

                    # Fetch and analyze emails in a worker thread (blocking Gmail/Groq calls)
                    job_emails, quota_hit, fetch_failed = await asyncio.to_thread(
                        _fetch_job_emails_in_thread, user.id, days_back, max_results, processed_message_ids
                    )
                    logger.info(f"User {user.email}: Found {len(job_emails)} job-related emails (quota_hit={quota_hit}, fetch_failed={fetch_failed})")
                    if quota_hit:
                        any_quota_hit = True

                    from app.services.job_matching import process_analysis_for_application

                    for item in job_emails:
                        email = item['email']
                        analysis = item['analysis']

                        # Skip if already processed this Gmail message
                        if email['id'] in processed_message_ids:
                            logger.info(f"Skipping already processed message: {email['subject'][:50]}...")
                            continue

                        outcome, app = process_analysis_for_application(email, analysis, user.id, db)
                        if outcome in ("updated", "created"):
                            user_saved_count += 1
                            logger.info(f"{outcome.capitalize()} application {app.id}: {app.company} - {app.role} ({app.status})")
                        else:
                            logger.info(f"Skipping ({outcome}): {email['subject'][:50]}...")

                    total_emails += len(job_emails)
                    total_applications += user_saved_count
                    logger.info(f"User {user.email}: {len(job_emails)} job-related emails, {user_saved_count} applications saved")
                    if fetch_failed:
                        if len(job_emails) == 0:
                            update_user_sync_status(user.id, "error", None, "Gmail fetch failed before any emails could be retrieved.", user_saved_count, "gmail_fetch_failed")
                        else:
                            update_user_sync_status(user.id, "error", f"{len(job_emails)}/{len(job_emails)}", f"Partial sync: Gmail fetch failed partway. Processed {user_saved_count} applications before the failure.", user_saved_count, "gmail_fetch_failed")
                    elif quota_hit:
                        update_user_sync_status(user.id, "error", f"{len(job_emails)}/{len(job_emails)}", f"Partial sync: {user_saved_count} applications found before hitting Groq quota. Sync again later to process remaining emails.", user_saved_count, "groq_quota_exceeded")
                    else:
                        update_user_sync_status(user.id, "completed", f"{len(job_emails)}/{len(job_emails)}", f"Scheduled sync completed: {user_saved_count} applications", user_saved_count)
                except Exception as e:
                    error_str = str(e)
                    logger.error(f"Failed to sync for user {user.email}: {e}")
                    update_user_sync_status(user.id, "error", None, f"Scheduled sync failed: {error_str}", None, "scheduled_sync_error")

                    # Detect quota errors (both Gmail and Groq)
                    if "Quota exceeded" in error_str or "rateLimitExceeded" in error_str or "Rate limit reached" in error_str:
                        if "gmail.googleapis.com" in error_str:
                            sync_history["last_sync_error_type"] = "gmail_quota_exceeded"
                            sync_history["last_sync_error"] = "Gmail API quota exceeded. Some emails were processed."
                        elif "groq" in error_str.lower():
                            if "tokens per minute" in error_str or "TPM" in error_str:
                                sync_history["last_sync_error_subtype"] = "tpm"
                                sync_history["last_sync_error"] = "Groq rate limit (TPM) reached. Wait a moment and try again."
                            elif "tokens per day" in error_str or "TPD" in error_str:
                                sync_history["last_sync_error_subtype"] = "tpd"
                                sync_history["last_sync_error"] = "Groq quota (TPD) exceeded. Wait for quota reset or change API key."
                            else:
                                sync_history["last_sync_error"] = "Groq quota exceeded. Some emails were processed."
                            sync_history["last_sync_error_type"] = "groq_quota_exceeded"

                    # Commit any partial results before error
                    try:
                        db.commit()
                    except:
                        pass
                finally:
                    end_user_sync(user.id)

            # Update sync history
            sync_history["last_sync"] = datetime.now()
            sync_history["last_sync_status"] = "success"
            if any_quota_hit:
                sync_history["last_sync_message"] = (
                    f"Partial sync: {total_emails} emails across {len(users_with_tokens)} users, "
                    f"found {total_applications} job applications (hit Groq quota, remaining emails not processed)"
                )
            else:
                sync_history["last_sync_message"] = (
                    f"Synced {total_emails} emails across {len(users_with_tokens)} users, "
                    f"found {total_applications} job applications"
                )

            logger.info(f"Scheduled sync completed: {sync_history['last_sync_message']}")

        finally:
            db.close()

    except Exception as e:
        error_str = str(e)
        logger.error(f"Scheduled sync failed: {e}")
        sync_history["last_sync_status"] = "failed"
        sync_history["last_sync_message"] = f"Error: {error_str}"

        # Detect quota errors
        if "Quota exceeded" in error_str or "rateLimitExceeded" in error_str or "Rate limit reached" in error_str:
            if "gmail.googleapis.com" in error_str:
                sync_history["last_sync_error_type"] = "gmail_quota_exceeded"
                sync_history["last_sync_error"] = "Gmail API quota exceeded."
            elif "groq" in error_str.lower():
                if "tokens per minute" in error_str or "TPM" in error_str:
                    sync_history["last_sync_error_subtype"] = "tpm"
                    sync_history["last_sync_error"] = "Groq rate limit (TPM) reached. Wait a moment and try again."
                elif "tokens per day" in error_str or "TPD" in error_str:
                    sync_history["last_sync_error_subtype"] = "tpd"
                    sync_history["last_sync_error"] = "Groq quota (TPD) exceeded. Wait for quota reset or change API key."
                else:
                    sync_history["last_sync_error"] = "Groq quota exceeded."
                sync_history["last_sync_error_type"] = "groq_quota_exceeded"


def start_scheduler():
    """Start the APScheduler with configured schedule"""

    schedule = os.getenv("SYNC_SCHEDULE", "0 18 * * *")

    print(f"DEBUG: Starting scheduler with schedule: {schedule}")

    # Add scheduled job
    scheduler.add_job(
        scheduled_sync,
        trigger=CronTrigger.from_crontab(
            schedule,
            timezone="Europe/Berlin"
        ),
        id="gmail_sync",
        name="Gmail Sync",
        replace_existing=True
    )

    print("DEBUG: Job added to scheduler")

    # Start scheduler if not already running
    if not scheduler.running:
        scheduler.start()

    print(f"DEBUG: Scheduler started, running: {scheduler.running}")

    # Get next execution time directly from APScheduler
    job = scheduler.get_job("gmail_sync")

    if job:
        sync_history["next_sync"] = job.next_run_time
        print(f"DEBUG: Next sync at: {sync_history['next_sync']}")

    logger.info(f"Scheduler started with schedule: {schedule}")
    logger.info(f"Next sync at: {sync_history['next_sync']}")


def get_sync_status():
    """Get current sync status"""

    job = scheduler.get_job("gmail_sync")

    if job:
        sync_history["next_sync"] = job.next_run_time
    else:
        sync_history["next_sync"] = None

    return {
        "last_sync": (
            sync_history["last_sync"].isoformat()
            if sync_history["last_sync"] else None
        ),
        "last_sync_status": sync_history["last_sync_status"],
        "last_sync_message": sync_history["last_sync_message"],
        "last_sync_error": sync_history["last_sync_error"],
        "last_sync_error_type": sync_history["last_sync_error_type"],
        "last_sync_error_subtype": sync_history["last_sync_error_subtype"],
        "next_sync": (
            sync_history["next_sync"].isoformat()
            if sync_history["next_sync"] else None
        ),
        "scheduler_running": scheduler.running
    }


def get_user_sync_status(user_id: int):
    """Get user-specific sync status for async sync"""
    return user_sync_status.get(user_id, {
        "status": "idle",
        "progress": "0/0",
        "message": "No sync in progress",
        "saved_count": 0,
        "error": None,
        "started_at": None
    })


def update_user_sync_status(user_id: int, status: str, progress: str = None, message: str = None, saved_count: int = None, error: str = None):
    """Update user sync status"""
    if user_id not in user_sync_status:
        user_sync_status[user_id] = {
            "status": "idle",
            "progress": "0/0",
            "message": "",
            "saved_count": 0,
            "error": None,
            "started_at": None
        }
    
    if status:
        user_sync_status[user_id]["status"] = status
    if progress:
        user_sync_status[user_id]["progress"] = progress
    if message:
        user_sync_status[user_id]["message"] = message
    if saved_count is not None:
        user_sync_status[user_id]["saved_count"] = saved_count
    if error:
        user_sync_status[user_id]["error"] = error
    if status == "processing" and user_sync_status[user_id]["started_at"] is None:
        user_sync_status[user_id]["started_at"] = datetime.now()
