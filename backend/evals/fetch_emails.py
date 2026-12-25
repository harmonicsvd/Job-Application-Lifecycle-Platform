"""
Fetch raw emails from Gmail into evals/emails_raw.jsonl for manual labeling.

No Groq calls - this only talks to Gmail, so it's free. Each line in the
output file is one email:

    {"id", "subject", "sender", "date", "snippet", "body", "expected": null}

After running, fill in "expected" for each email (see LABELING.md), then run:

    python evals/run_evals.py

Usage (from backend/, conda env job-tracker):

    python evals/fetch_emails.py --days-back 120 --count 60
    python evals/fetch_emails.py --days-back 90 --count 40 --seed 7
"""

import argparse
import json
import os
import random
import sys
import time
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.utils.ipv4 import force_ipv4

force_ipv4()  # before any googleapiclient HTTP happens

from app.database import SessionLocal
from app.services.gmail_service import GmailService

OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails_raw.jsonl")
BODY_LIMIT = 4000  # Groq prompt truncates at 3000; keep a bit extra for labeling context


def collect_message_ids(service: GmailService, query: str, limit: int) -> list:
    """Page through messages.list (cheap) to gather candidate IDs across the
    whole window, so the final sample spans the full date range instead of
    only the newest emails."""
    ids = []
    page_token = None
    while len(ids) < limit:
        results = service.service.users().messages().list(
            userId="me",
            q=query,
            maxResults=min(100, limit - len(ids)),
            pageToken=page_token,
        ).execute()
        messages = results.get("messages", [])
        if not messages:
            break
        ids.extend(m["id"] for m in messages)
        page_token = results.get("nextPageToken")
        if not page_token:
            break
    return ids[:limit]


def fetch_details_paced(service: GmailService, ids: list, delay: float) -> list:
    """Fetch full message bodies one at a time with a delay. Gmail's per-user
    per-minute quota (~50 full-message gets/min) is easy to hit otherwise."""
    emails = []
    for i, mid in enumerate(ids, 1):
        data = service._get_email_details(mid)
        if data:
            emails.append(data)
        if i % 20 == 0:
            print(f"  fetched {i}/{len(ids)}")
        time.sleep(delay)
    return emails


def main():
    parser = argparse.ArgumentParser(description="Dump raw Gmail emails for eval labeling")
    parser.add_argument("--user-id", type=int, default=6, help="User whose Gmail to fetch (default: 6)")
    parser.add_argument("--days-back", type=int, default=120, help="How many days of mail to draw from")
    parser.add_argument("--count", type=int, default=60, help="How many emails to keep in the dataset")
    parser.add_argument("--pool-size", type=int, default=300, help="How many message bodies to fetch")
    parser.add_argument("--id-scan", type=int, default=1500, help="How many message IDs to scan (cheap) before sampling")
    parser.add_argument("--delay", type=float, default=0.8, help="Seconds between message fetches (Gmail quota)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible sampling")
    parser.add_argument("--output", default=OUTPUT_PATH, help="Output JSONL path")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        service = GmailService(user_id=args.user_id, db=db)
    except Exception as e:
        print(f"Failed to build Gmail service: {e}")
        sys.exit(1)

    date_filter = (datetime.now() - timedelta(days=args.days_back)).strftime("%Y/%m/%d")
    query = f"after:{date_filter} category:primary"

    print(f"Listing up to {args.id_scan} message IDs matching: {query}")
    all_ids = collect_message_ids(service, query, args.id_scan)
    print(f"Got {len(all_ids)} IDs; sampling {args.pool_size} to fetch bodies...")

    # Sample IDs *before* fetching bodies so the pool spans the whole window
    # instead of being biased toward the newest mail.
    random.seed(args.seed)
    ids = random.sample(all_ids, min(args.pool_size, len(all_ids)))

    pool = fetch_details_paced(service, ids, args.delay)
    print(f"Fetched {len(pool)} full emails")

    if len(pool) < args.count:
        print(f"Warning: only {len(pool)} emails fetched, keeping all of them")
        sample = pool
    else:
        random.seed(args.seed)
        sample = random.sample(pool, args.count)

    # Oldest-first so labels cover the window; parse RFC 2822 dates properly
    # (raw strings don't sort chronologically).
    def _sort_key(e):
        try:
            return parsedate_to_datetime(e.get("date", ""))
        except (TypeError, ValueError):
            return datetime.min
    sample.sort(key=_sort_key)

    with open(args.output, "w") as f:
        for email in sample:
            record = {
                "id": email.get("id"),
                "subject": email.get("subject", ""),
                "sender": email.get("sender", ""),
                "date": email.get("date", ""),
                "snippet": email.get("snippet", ""),
                "body": (email.get("body") or "")[:BODY_LIMIT],
                "expected": None,
            }
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Wrote {len(sample)} emails to {args.output}")
    print("Next: label each line's \"expected\" field (see LABELING.md), then run evals/run_evals.py")


if __name__ == "__main__":
    main()
