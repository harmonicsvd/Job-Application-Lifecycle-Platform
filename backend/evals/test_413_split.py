"""Verify the 413 split-and-retry path: force an oversized batch and confirm
no email is skipped - every email should get a real analysis, not a default."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.services.groq_service import GroqAIService

HERE = os.path.dirname(os.path.abspath(__file__))
recs = [json.loads(l) for l in open(os.path.join(HERE, "emails_raw.jsonl"))][:12]
emails = [{"subject": r["subject"], "sender": r["sender"], "body": r["body"], "date": r["date"]} for r in recs]

svc = GroqAIService(user_id=6)
# Disable packing: huge budget + count cap = one giant request -> guaranteed 413
svc.TOKEN_BUDGET = 10_000_000

print(f"Analyzing {len(emails)} emails as ONE oversized request...")
results = svc.analyze_emails_batch(emails, batch_size=len(emails))

real = [r for r in results if "error" not in (r.reasoning or "").lower()]
failed = [r for r in results if "error" in (r.reasoning or "").lower()]
print(f"\nResults: {len(results)} total | {len(real)} real analyses | {len(failed)} error-defaults")
for r in failed:
    print(f"  FAILED: {(r.reasoning or '')[:100]}")
print(f"Tokens used: {svc.total_prompt_tokens + svc.total_completion_tokens:,}")
