"""Shared job-application matching logic used by both the manual Gmail sync
(gmail.py) and the scheduled sync (scheduler.py).

Normalizes company/role strings so cosmetic variants ("Tech&AI" vs
"Tech & AI", extra whitespace, case) don't create duplicate rows, and treats
sentinel values like "Unknown"/"N/A" as missing data.
"""

import re
from datetime import datetime, timezone
from typing import Optional, Tuple

from dateutil import parser as dateutil_parser
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import JobApplication, JobStatus, ProcessedEmail
from app.schemas_ai import EmailType

# Values the LLM sometimes returns instead of real data
_SENTINELS = {"unknown", "n/a", "na", "none", "null", "tbd", "notspecified", "notapplicable"}


def normalize_text(value: Optional[str]) -> str:
    """Aggressive normalization for comparison: lowercase, '&' -> ' and ',
    strip everything non-alphanumeric. 'Tech & AI' and 'Tech&AI' both
    become 'techandai'."""
    if not value:
        return ""
    s = value.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]", "", s)


def clean_field(value: Optional[str]) -> Optional[str]:
    """Return the stripped value, or None if it's missing/a sentinel like 'Unknown'."""
    if not value:
        return None
    s = value.strip()
    if not s or normalize_text(s) in _SENTINELS:
        return None
    return s


def calculate_similarity(str1: str, str2: str) -> float:
    from difflib import SequenceMatcher
    if not str1 or not str2:
        return 0.0
    return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()


def find_matching_application(
    company: Optional[str],
    role: Optional[str],
    subject: Optional[str],
    user_id: int,
    db: Session,
) -> Tuple[Optional[JobApplication], bool]:
    """Find an existing application this email likely belongs to.

    Returns (application_or_None, can_create_new):
      - (app, False)  -> update the existing application
      - (None, True)  -> no match, safe to create a new application
      - (None, False) -> cannot determine which application this belongs to
                         (e.g. role unknown and company has multiple apps);
                         caller should skip for review rather than create
                         an "Unknown" row.
    """
    company = clean_field(company)
    role = clean_field(role)

    role_n = normalize_text(role) if role else ""

    apps = db.query(JobApplication).filter(JobApplication.user_id == user_id).all()

    def norm_company(app) -> str:
        return normalize_text(app.company)

    def most_recent(candidates):
        def key(a):
            ts = a.updated_at or a.created_at
            return (ts.timestamp() if ts else 0.0, a.id or 0)
        return max(candidates, key=key)

    # Company unknown but role known: still trackable. Dedupe against other
    # "Unknown"-company rows by normalized role; otherwise allow creation.
    if not company:
        if not role_n:
            return None, False
        unknown_co_apps = [
            a for a in apps
            if norm_company(a) in ("", "unknown") and normalize_text(a.role) == role_n
        ]
        if unknown_co_apps:
            return most_recent(unknown_co_apps), False
        return None, True

    comp_n = normalize_text(company)

    # 1. Normalized company + role exact match (any subject).
    #    Catches "Tech&AI" vs "Tech & AI" and other cosmetic variants.
    if role_n:
        matches = [
            a for a in apps
            if norm_company(a) == comp_n and normalize_text(a.role) == role_n
        ]
        if matches:
            return most_recent(matches), False

    # 2. Role unknown: company + exact subject match
    if not role_n and subject:
        matches = [
            a for a in apps
            if norm_company(a) == comp_n and a.email_subject == subject
        ]
        if matches:
            return most_recent(matches), False

    # 3. Role unknown: if the company has exactly ONE application, this
    #    status-update email almost certainly belongs to it.
    if not role_n:
        comp_apps = [a for a in apps if norm_company(a) == comp_n]
        if len(comp_apps) == 1:
            return comp_apps[0], False
        return None, False  # ambiguous or no company apps -> skip for review

    # 4. Fuzzy fallback for known roles.
    #    Same company (exact or normalized-equal): only merge when roles are
    #    near-identical (>0.9) so genuinely different roles still create new rows.
    #    Different company spelling: company_sim > 0.6 AND role_sim > 0.5.
    for app in apps:
        company_sim = calculate_similarity(company, app.company or "")
        same_company = company_sim == 1.0 or norm_company(app) == comp_n
        role_sim = calculate_similarity(role, app.role or "")

        if same_company:
            if role_sim > 0.9:
                return app, False
            continue
        if company_sim > 0.6 and role_sim > 0.5:
            return app, False

    return None, True


def find_similar_application(company: str, role: str, user_id: int, db: Session):
    """Backwards-compatible wrapper around find_matching_application.
    Ignores subject matching; used by tests and legacy callers."""
    app, _ = find_matching_application(company, role, None, user_id, db)
    return app


_STATUS_MAPPING = {
    'Applied': JobStatus.APPLIED,
    'Interviewing': JobStatus.INTERVIEWING,
    'Offer': JobStatus.OFFER,
    'Rejected': JobStatus.REJECTED,
    'Withdrawn': JobStatus.WITHDRAWN
}

_EMAIL_TYPE_MAPPING = {
    EmailType.APPLICATION_CONFIRMATION: JobStatus.APPLIED,
    EmailType.INTERVIEW_INVITATION: JobStatus.INTERVIEWING,
    EmailType.REJECTION: JobStatus.REJECTED,
    EmailType.OFFER: JobStatus.OFFER,
    EmailType.FOLLOW_UP: JobStatus.APPLIED,
}

_STATUS_HIERARCHY = {
    JobStatus.APPLIED: 1,
    JobStatus.INTERVIEWING: 2,
    JobStatus.OFFER: 3,
    JobStatus.REJECTED: 4,
    JobStatus.WITHDRAWN: 5
}


def _map_status(analysis, default: JobStatus) -> JobStatus:
    if analysis.application_status:
        return _STATUS_MAPPING.get(analysis.application_status.value, default)
    return _EMAIL_TYPE_MAPPING.get(analysis.email_type, default)


def _extract_app_date(analysis, email: dict):
    app_date = analysis.application_date
    if not app_date:
        try:
            app_date = dateutil_parser.parse(email['date'])
        except Exception:
            app_date = None
    if app_date and app_date.tzinfo is not None:
        app_date = app_date.astimezone(timezone.utc).replace(tzinfo=None)
    return app_date


def _mark_processed(db: Session, user_id: int, message_id: Optional[str]):
    """Record a Gmail message ID as fully handled so future syncs skip it.
    Called only after the email has been matched/saved/skipped - never before,
    so a crash mid-save leaves the email eligible for retry."""
    if not message_id:
        return
    exists = db.query(ProcessedEmail.id).filter(
        ProcessedEmail.user_id == user_id,
        ProcessedEmail.gmail_message_id == message_id,
    ).first()
    if not exists:
        db.add(ProcessedEmail(user_id=user_id, gmail_message_id=message_id))
        db.commit()


def process_analysis_for_application(email: dict, analysis, user_id: int, db: Session):
    """Match an analyzed email to an existing application and update it, or
    create a new application. Shared by the manual Gmail sync and the
    scheduled sync so both behave identically.

    Marks the Gmail message as processed only after it has been fully handled,
    so interrupted syncs retry the email instead of losing it.

    Returns (outcome, application):
      outcome is one of:
        "skipped_ad"       - job ad / not job related
        "skipped_missing"  - both company and role missing
        "skipped_ambiguous"- role unknown and company match is ambiguous
        "skipped_status"   - matched app already has an equal/higher status,
                             or this message was already saved
        "updated"          - existing application updated
        "created"          - new application created
      application is the JobApplication row for "updated"/"created"/"skipped_status",
      else None.
    """
    outcome, app = _process_analysis_for_application(email, analysis, user_id, db)
    _mark_processed(db, user_id, email.get('id'))
    return outcome, app


def _process_analysis_for_application(email: dict, analysis, user_id: int, db: Session):
    if analysis.email_type in ('other_job_related', 'not_job_related'):
        return "skipped_ad", None

    # Idempotency: this exact Gmail message already produced a row - do nothing.
    message_id = email.get('id')
    if message_id:
        already = db.query(JobApplication).filter(
            JobApplication.user_id == user_id,
            JobApplication.gmail_message_id == message_id,
        ).first()
        if already:
            return "skipped_status", already

    company_name = clean_field(analysis.company_name)
    job_title = clean_field(analysis.job_title)

    if not company_name and not job_title:
        return "skipped_missing", None

    existing, can_create = find_matching_application(
        company_name, job_title, email['subject'], user_id, db
    )

    app_date = _extract_app_date(analysis, email)

    if existing:
        new_status = _map_status(analysis, existing.status)
        if _STATUS_HIERARCHY.get(new_status, 0) >= _STATUS_HIERARCHY.get(existing.status, 0):
            existing.status = new_status
            existing.notes = f"AI analysis: {analysis.reasoning}"
            existing.updated_at = datetime.now()
            if app_date and (not existing.application_date or app_date > existing.application_date):
                existing.application_date = app_date
            db.commit()
            db.refresh(existing)
            return "updated", existing
        return "skipped_status", existing

    if not can_create:
        return "skipped_ambiguous", None

    new_application = JobApplication(
        user_id=user_id,
        gmail_message_id=message_id,
        company=company_name or "Unknown",
        role=job_title or "Unknown",
        status=_map_status(analysis, JobStatus.APPLIED),
        application_date=app_date,
        email_subject=email['subject'],
        email_sender=email['sender'],
        notes=f"AI analysis: {analysis.reasoning}"
    )
    db.add(new_application)
    try:
        db.commit()
    except IntegrityError:
        # Unique constraint (user_id, gmail_message_id) caught a concurrent
        # insert - the row already exists, treat as handled.
        db.rollback()
        existing = db.query(JobApplication).filter(
            JobApplication.user_id == user_id,
            JobApplication.gmail_message_id == message_id,
        ).first() if message_id else None
        return ("skipped_status", existing) if existing else ("skipped_status", None)
    db.refresh(new_application)
    return "created", new_application
