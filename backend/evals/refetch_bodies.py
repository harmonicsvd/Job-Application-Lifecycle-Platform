"""One-off: refetch bodies for existing emails_raw.jsonl records (keeps labels)."""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.utils.ipv4 import force_ipv4
force_ipv4()

from app.database import SessionLocal
from app.services.gmail_service import GmailService

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails_raw.jsonl")
BODY_LIMIT = 8000

recs = [json.loads(l) for l in open(PATH)]
db = SessionLocal()
svc = GmailService(user_id=6, db=db)

for i, r in enumerate(recs, 1):
    data = svc._get_email_details(r["id"])
    if data:
        r["body"] = data["body"][:BODY_LIMIT]
        r["snippet"] = data.get("snippet", r["snippet"])
    else:
        print(f"  [{i}] fetch failed for {r['id']}")
    if i % 10 == 0:
        print(f"{i}/{len(recs)}")
    time.sleep(0.8)

with open(PATH, "w") as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("done")
