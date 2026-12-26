"""Shared job-application matching logic used by both the manual Gmail sync
(gmail.py) and the scheduled sync (scheduler.py).

Normalizes company/role strings so cosmetic variants ("Tech&AI" vs
"Tech & AI", extra whitespace, case) don't create duplicate rows, and treats
sentinel values like "Unknown"/"N/A" as missing data.
"""

import re
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.models import JobApplication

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
