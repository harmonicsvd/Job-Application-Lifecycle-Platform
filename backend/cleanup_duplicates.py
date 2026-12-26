"""Clean up duplicate / junk job_applications rows.

Groups rows by (user, normalized company, normalized role) — the same
normalization used by app/services/job_matching.py — and merges each group
into the single best row (highest status rank, then earliest created).

Also deletes rows where BOTH company and role are "Unknown"-ish junk.

IMPORTANT: gmail_message_ids of deleted rows are copied into
processed_emails so the next sync doesn't recreate them.

Usage:
    python cleanup_duplicates.py            # dry run (default)
    python cleanup_duplicates.py --apply    # actually delete
"""

import os
import sys
import re
from collections import defaultdict

from dotenv import load_dotenv
load_dotenv()

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, JobApplication, ProcessedEmail
from app.services.job_matching import normalize_text, clean_field

DATABASE_URL = os.environ["DATABASE_URL"]

STATUS_RANK = {
    "APPLIED": 1,
    "INTERVIEWING": 2,
    "OFFER": 3,
    "REJECTED": 4,
    "WITHDRAWN": 5,
}

UNKNOWN = "«unknown»"


def keys(app):
    comp = normalize_text(clean_field(app.company)) or UNKNOWN
    role = normalize_text(clean_field(app.role)) or UNKNOWN
    return comp, role


def rank(app):
    return STATUS_RANK.get(str(app.status).split(".")[-1].upper(), 0)


def main():
    apply = "--apply" in sys.argv
    engine = create_engine(DATABASE_URL)
    db = sessionmaker(bind=engine)()

    apps = db.query(JobApplication).order_by(JobApplication.created_at).all()
    print(f"Total applications: {len(apps)}\n")

    groups = defaultdict(list)
    junk = []
    for a in apps:
        comp, role = keys(a)
        if comp == UNKNOWN and role == UNKNOWN:
            junk.append(a)
        else:
            groups[(a.user_id, comp, role)].append(a)

    # Merge groups with >1 row
    merges = {k: v for k, v in groups.items() if len(v) > 1}
    deletions = []   # (row, reason)
    keeps = {}

    for (uid, comp, role), members in sorted(merges.items()):
        # keep: highest status rank; tiebreak earliest created
        top_rank = max(rank(a) for a in members)
        top = [a for a in members if rank(a) == top_rank]
        keep = min(top, key=lambda a: a.created_at.timestamp() if a.created_at else 0)
        keeps[(uid, comp, role)] = keep
        for a in members:
            if a.id != keep.id:
                deletions.append((a, f"duplicate of id={keep.id} ({keep.company} / {keep.role} / {keep.status})"))
        print(f"MERGE user={uid} '{comp}' / '{role}': {len(members)} rows -> keep id={keep.id} "
              f"({keep.company} | {keep.role} | {keep.status}), delete {[a.id for a in members if a.id != keep.id]}")
        for a in members:
            if a.id != keep.id:
                print(f"    - id={a.id} {a.company} | {a.role} | {a.status} | subj={a.email_subject[:50]}")

    for a in junk:
        deletions.append((a, "junk: company and role both Unknown"))
        print(f"JUNK  id={a.id} user={a.user_id} | subj={a.email_subject[:60]}")

    if not deletions:
        print("\nNothing to clean.")
        return

    # Ids to preserve in processed_emails so deleted rows don't resurrect
    keep_ids = {a.id for a in keeps.values()}
    existing_processed = {
        r.gmail_message_id for r in
        db.query(ProcessedEmail.gmail_message_id)
        .filter(ProcessedEmail.user_id.in_({a.user_id for a, _ in deletions}))
        .all()
    }
    to_record = set()
    for a, _ in deletions:
        if a.id in keep_ids:
            continue
        mid = a.gmail_message_id
        if mid and mid not in existing_processed:
            # don't re-record the kept row's message id? it's fine - it stays in JobApplication anyway
            to_record.add((a.user_id, mid))

    print(f"\nPlan: delete {len(deletions)} rows, record {len(to_record)} message ids in processed_emails")
    if not apply:
        print("Dry run — pass --apply to execute.")
        return

    for a, _ in deletions:
        db.delete(a)
    for uid, mid in to_record:
        db.add(ProcessedEmail(user_id=uid, gmail_message_id=mid))
    db.commit()
    print(f"Done. Deleted {len(deletions)} rows.")


if __name__ == "__main__":
    main()
