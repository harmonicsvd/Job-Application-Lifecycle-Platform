from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone
from app.services.email_processor import EmailProcessor
from app.database import get_db, SessionLocal
from app.models import JobApplication, JobStatus, ProcessedEmail
from app.schemas import JobApplicationCreate, JobApplicationResponse
from app.schemas_ai import EmailType
from dateutil import parser as dateutil_parser
from app.auth import get_current_user
from app.models import User
from app.services.job_matching import (
    calculate_similarity,
    clean_field,
    find_matching_application,
    find_similar_application,
)

router = APIRouter(prefix="/api/gmail", tags=["gmail"])


async def run_sync_background(user_id: int, days_back: int, max_results: int, batch_size: int):
    """Run sync in background and update status"""
    from app.scheduler import update_user_sync_status
    import asyncio
    
    db = SessionLocal()
    try:
        saved_applications = []
        
        # Update status
        update_user_sync_status(user_id, "processing", f"0/{max_results}", "Starting sync...")
        
        # Initialize processor
        processor = EmailProcessor(user_id=user_id, db=db)
        
        # Get already processed Gmail message IDs for this user
        # (saved applications + every email ever analyzed, job-related or not)
        processed_message_ids = set(
            row.gmail_message_id for row in
            db.query(JobApplication.gmail_message_id)
            .filter(JobApplication.user_id == user_id)
            .filter(JobApplication.gmail_message_id.isnot(None))
            .all()
        ) | set(
            row.gmail_message_id for row in
            db.query(ProcessedEmail.gmail_message_id)
            .filter(ProcessedEmail.user_id == user_id)
            .all()
        )
        print(f"Found {len(processed_message_ids)} already processed message IDs")
        
        # Fetch and analyze emails, filter for job applications only
        def _scan_progress(done: int, total: int, message: str):
            update_user_sync_status(user_id, None, f"{done}/{total}", message)

        job_emails, quota_hit, fetch_failed = await processor.get_job_applications_only(
            days_back=days_back, max_results=max_results, batch_size=batch_size,
            progress_callback=_scan_progress,
            processed_message_ids=processed_message_ids
        )
        print(f"Found {len(job_emails)} job-related emails, quota_hit={quota_hit}, fetch_failed={fetch_failed}")
        
        update_user_sync_status(user_id, None, f"0/{len(job_emails)}", "Saving applications...")
        
        for idx, item in enumerate(job_emails):
            email = item['email']
            analysis = item['analysis']

            # Update progress
            update_user_sync_status(user_id, None, f"{idx+1}/{len(job_emails)}", "Saving applications...")
            print(f"[Sync] Processing email {idx+1}/{len(job_emails)}: {email['subject'][:40]}...")
            
            # Skip if already processed this Gmail message
            if email['id'] in processed_message_ids:
                print(f"Skipping already processed message: {email['subject'][:50]}...")
                continue
            
            print(f"Email: {email['subject'][:50]}...")
            print(f"Type: {analysis.email_type}")
            
            # Skip if not a real application (job ads, etc.)
            if analysis.email_type in ['other_job_related', 'not_job_related']:
                print("  -> Skipping (job ad)")
                continue
            
            # Normalize sentinel values ("Unknown", "N/A", ...) to missing
            company_name = clean_field(analysis.company_name)
            job_title = clean_field(analysis.job_title)

            # Skip only if BOTH company and role are missing
            if not company_name and not job_title:
                print(f"  -> Skipping (missing company and role - requires review)")
                continue

            # Skip if role is missing and we can't confidently attach this
            # email to an existing application (avoids "Unknown" role rows)
            existing, can_create = find_matching_application(
                company_name, job_title, email['subject'], user_id, db
            )
            print(f"  -> Match result: existing={existing.id if existing else None}, can_create={can_create}")
            if existing:
                print(f"  -> Matched application: {existing.company} - {existing.role}")
            elif not can_create:
                print(f"  -> Skipping (role unknown, ambiguous company match - requires review)")
                continue
            
            # Create new job application
            # Convert application date if available
            app_date = analysis.application_date
            if not app_date:
                try:
                    email_date_str = email['date']
                    app_date = dateutil_parser.parse(email_date_str)
                except:
                    app_date = None

            # Normalize to naive UTC so it can be compared with DB datetimes
            if app_date and app_date.tzinfo is not None:
                app_date = app_date.astimezone(timezone.utc).replace(tzinfo=None)

            if existing:
                # Update existing application with new status
                print("  -> Updating existing application")
                status_mapping = {
                    'Applied': JobStatus.APPLIED,
                    'Interviewing': JobStatus.INTERVIEWING,
                    'Offer': JobStatus.OFFER,
                    'Rejected': JobStatus.REJECTED,
                    'Withdrawn': JobStatus.WITHDRAWN
                }
                
                if analysis.application_status:
                    new_status = status_mapping.get(analysis.application_status.value, existing.status)
                else:
                    email_type_mapping = {
                        EmailType.APPLICATION_CONFIRMATION: JobStatus.APPLIED,
                        EmailType.INTERVIEW_INVITATION: JobStatus.INTERVIEWING,
                        EmailType.REJECTION: JobStatus.REJECTED,
                        EmailType.OFFER: JobStatus.OFFER,
                        EmailType.FOLLOW_UP: JobStatus.APPLIED,
                    }
                    new_status = email_type_mapping.get(analysis.email_type, existing.status)
                
                status_hierarchy = {
                    JobStatus.APPLIED: 1,
                    JobStatus.INTERVIEWING: 2,
                    JobStatus.OFFER: 3,
                    JobStatus.REJECTED: 4,
                    JobStatus.WITHDRAWN: 5
                }
                
                if status_hierarchy.get(new_status, 0) >= status_hierarchy.get(existing.status, 0):
                    existing.status = new_status
                    existing.notes = f"AI analysis: {analysis.reasoning}"
                    existing.updated_at = datetime.now()
                    if app_date and (not existing.application_date or app_date > existing.application_date):
                        existing.application_date = app_date
                    db.commit()
                    db.refresh(existing)
                    saved_applications.append(existing)
                    continue
                else:
                    print(f"  -> Skipping status update (keeping {existing.status} instead of {new_status})")
            
            # Map AI status to our JobStatus enum
            status_mapping = {
                'Applied': JobStatus.APPLIED,
                'Interviewing': JobStatus.INTERVIEWING,
                'Offer': JobStatus.OFFER,
                'Rejected': JobStatus.REJECTED,
                'Withdrawn': JobStatus.WITHDRAWN
            }
            
            if analysis.application_status:
                status = status_mapping.get(analysis.application_status.value, JobStatus.APPLIED)
            else:
                email_type_mapping = {
                    EmailType.APPLICATION_CONFIRMATION: JobStatus.APPLIED,
                    EmailType.INTERVIEW_INVITATION: JobStatus.INTERVIEWING,
                    EmailType.REJECTION: JobStatus.REJECTED,
                    EmailType.OFFER: JobStatus.OFFER,
                    EmailType.FOLLOW_UP: JobStatus.APPLIED,
                }
                status = email_type_mapping.get(analysis.email_type, JobStatus.APPLIED)
            
            new_application = JobApplication(
                user_id=user_id,
                gmail_message_id=email['id'],
                company=company_name or "Unknown",
                role=job_title or "Unknown",
                status=status,
                application_date=app_date,
                email_subject=email['subject'],
                email_sender=email['sender'],
                notes=f"AI analysis: {analysis.reasoning}"
            )
            
            db.add(new_application)
            db.commit()
            db.refresh(new_application)
            
            saved_applications.append(new_application)
            update_user_sync_status(user_id, None, None, None, len(saved_applications))
        
        # Mark as completed or partial/error based on fetch/quota failures
        print(f"[Sync] Processing complete. Total job emails: {len(job_emails)}, Saved: {len(saved_applications)}, quota_hit={quota_hit}, fetch_failed={fetch_failed}")

        if fetch_failed:
            # Gmail fetch aborted early - do not claim success
            if len(saved_applications) == 0 and len(job_emails) == 0:
                update_user_sync_status(user_id, "error", None, "Gmail fetch failed before any emails could be retrieved. Check your connection and try again.", len(saved_applications), "gmail_fetch_failed")
                print(f"[Sync] Status updated to 'error' (gmail fetch failed, nothing fetched)")
            else:
                update_user_sync_status(user_id, "error", f"{len(job_emails)}/{len(job_emails)}", f"Partial sync: Gmail fetch failed partway. Processed {len(saved_applications)} applications before the failure.", len(saved_applications), "gmail_fetch_failed")
                print(f"[Sync] Status updated to 'error' (partial, gmail fetch failed)")
        elif quota_hit:
            if len(saved_applications) == 0:
                # Quota hit but no results processed - show error
                update_user_sync_status(user_id, "error", f"{len(job_emails)}/{len(job_emails)}", "Groq quota exceeded. No emails were processed. Please wait for quota reset or change API key.", len(saved_applications), "groq_quota_exceeded:tpd")
                print(f"[Sync] Status updated to 'error' (quota hit, no results)")
            else:
                # Quota hit but some results processed - report as partial/error so UI doesn't claim full success
                update_user_sync_status(user_id, "error", f"{len(job_emails)}/{len(job_emails)}", f"Partial sync: Found {len(saved_applications)} job applications before hitting Groq quota. Sync again later to process remaining emails.", len(saved_applications), "groq_quota_exceeded")
                print(f"[Sync] Status updated to 'error' (partial)")
        else:
            # Normal completion
            update_user_sync_status(user_id, "completed", f"{len(job_emails)}/{len(job_emails)}", f"Sync completed! Found {len(saved_applications)} job applications", len(saved_applications))
            print(f"[Sync] Status updated to 'completed'")
        
    except Exception as e:
        error_str = str(e)
        print(f"[Sync] Background sync error: {e}")
        import traceback
        traceback.print_exc()

        # Detect quota errors
        if "Quota exceeded" in error_str or "rateLimitExceeded" in error_str or "Rate limit reached" in error_str:
            if "gmail.googleapis.com" in error_str:
                update_user_sync_status(user_id, "error", None, "Gmail API quota exceeded. Please try again later.", None, "gmail_quota_exceeded")
            elif "groq" in error_str.lower():
                if "tokens per minute" in error_str or "TPM" in error_str:
                    update_user_sync_status(user_id, "error", None, "Groq rate limit (TPM) reached. Wait a moment and try again.", None, "groq_quota_exceeded:tpm")
                elif "tokens per day" in error_str or "TPD" in error_str:
                    update_user_sync_status(user_id, "error", None, "Groq quota (TPD) exceeded. Wait for quota reset or change API key.", None, "groq_quota_exceeded:tpd")
                else:
                    update_user_sync_status(user_id, "error", None, "Groq quota exceeded. Some emails were processed.", None, "groq_quota_exceeded")
        else:
            update_user_sync_status(user_id, "error", None, f"Error: {error_str}", None, "unknown")
    finally:
        from app.scheduler import end_user_sync
        end_user_sync(user_id)
        db.close()


def _run_sync_in_thread(user_id: int, days_back: int, max_results: int, batch_size: int):
    """Run the async sync coroutine on a dedicated event loop in a worker thread.

    The Gmail/Groq calls inside are synchronous and would block the main
    event loop for minutes if run via asyncio.create_task.
    """
    import asyncio
    asyncio.run(run_sync_background(user_id, days_back, max_results, batch_size))


@router.post("/sync")
async def sync_gmail_emails(
    days_back: int = 7,
    max_results: int = 50,
    batch_size: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Start async sync job and return immediately with job ID
    """
    import asyncio

    # Generate job ID
    job_id = f"sync_{current_user.id}_{datetime.now().timestamp()}"

    # Prevent concurrent syncs for the same user (e.g. manual + scheduled)
    from app.scheduler import update_user_sync_status, try_start_user_sync
    if not try_start_user_sync(current_user.id):
        return {
            "job_id": job_id,
            "status": "already_running",
            "message": "A sync is already in progress for this user"
        }

    # Initialize status
    update_user_sync_status(current_user.id, "processing", f"0/{max_results}", "Sync started...")

    # Run sync in a worker thread so blocking Gmail/Groq calls don't freeze the event loop
    loop = asyncio.get_running_loop()
    loop.run_in_executor(None, _run_sync_in_thread, current_user.id, days_back, max_results, batch_size)
    
    # Return immediately
    return {
        "job_id": job_id,
        "status": "started",
        "message": "Sync started in background"
    }


@router.get("/sync-status")
def get_user_sync_status(current_user: User = Depends(get_current_user)):
    """Get user-specific sync status for polling"""
    from app.scheduler import get_user_sync_status
    return get_user_sync_status(current_user.id)


@router.post("/reprocess")
def reprocess_emails(
    days_back: int = 1,
    subject_contains: str = "",
    sender_contains: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clear processed_emails markers for emails matching a subject substring,
    so the next sync re-analyzes them. Use after deleting a wrongly-created
    application whose email is now blocked by the dedup ledger."""
    if not subject_contains.strip():
        raise HTTPException(status_code=400, detail="subject_contains is required")

    from app.services.gmail_service import GmailService
    gmail_service = GmailService(user_id=current_user.id, db=db)
    matches = gmail_service.find_messages_by_subject(days_back, subject_contains, sender_contains)

    if not matches:
        return {"matched": 0, "cleared": 0, "existing_applications": 0, "emails": []}

    message_ids = [m['id'] for m in matches]

    # Warn about JobApplication rows still holding these message IDs -
    # they also feed the dedup set, so the email would still be skipped.
    existing_apps = db.query(JobApplication).filter(
        JobApplication.user_id == current_user.id,
        JobApplication.gmail_message_id.in_(message_ids)
    ).all()

    cleared = db.query(ProcessedEmail).filter(
        ProcessedEmail.user_id == current_user.id,
        ProcessedEmail.gmail_message_id.in_(message_ids)
    ).delete(synchronize_session=False)
    db.commit()

    return {
        "matched": len(matches),
        "cleared": cleared,
        "existing_applications": len(existing_apps),
        "emails": matches
    }


@router.get("/health")
def gmail_health_check():
    """Check if Gmail service is accessible"""
    try:
        from app.services.gmail_service import GmailService
        gmail_service = GmailService()
        return {"status": "healthy", "service": "gmail"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))