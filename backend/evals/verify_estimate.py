"""Verify estimate_tokens() against real prompt_tokens from a past eval run."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.services.groq_service import GroqAIService, estimate_tokens

recs = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails_raw.jsonl"))]
emails = [{"subject": r["subject"], "sender": r["sender"], "body": r["body"], "date": r["date"]} for r in recs]
svc = GroqAIService(user_id=6)

SYSTEM = "You are an expert at analyzing job application emails. Extract information accurately and return ONLY valid JSON. Return null for any missing information."
# actual prompt_tokens logged during the batch-5 eval run (batch 7 was 413-rejected at ~9582 requested)
ACTUAL = [6526, 5611, 5216, 3771, 3686, 6310, None, 5383, 4049, 6293, 6203, 5961]

print(f"{'batch':>5} {'n':>3} {'est':>6} {'actual':>7} {'est/act':>7}")
for i in range(0, len(emails), 5):
    b = emails[i:i + 5]
    est = estimate_tokens(SYSTEM) + estimate_tokens(svc._build_batch_prompt(b, None))
    act = ACTUAL[i // 5] if i // 5 < len(ACTUAL) else None
    print(f"{i//5+1:>5} {len(b):>3} {est:>6} {act if act else '-':>7} {(est/act):>7.2f}" if act else f"{i//5+1:>5} {len(b):>3} {est:>6} {'-':>7} {'-':>7}")
