"""Draft-label unlabeled eval emails using the Groq model itself.

Fills each record's "expected" block in the input JSONL with the model's
prediction, and writes a compact review file (subject -> draft label) so a
human can verify/correct quickly. Model-graded labels are DRAFTS - always
review before treating results as ground truth.

Usage (from backend/, conda env job-tracker):

    python evals/label_draft.py --dataset evals/emails_raw_v2.jsonl
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.utils.ipv4 import force_ipv4
force_ipv4()

from app.services.groq_service import GroqAIService

RESULTS_DIR = os.path.dirname(os.path.abspath(__file__))


def to_expected(analysis):
    """Map EmailAnalysisResult -> the 'expected' label format."""
    if not analysis.is_job_related or analysis.email_type is None:
        return {"is_job_related": False, "email_type": "not_job_related"}
    et = analysis.email_type.value if hasattr(analysis.email_type, "value") else analysis.email_type
    st = analysis.application_status.value if hasattr(analysis.application_status, "value") else analysis.application_status
    return {
        "is_job_related": True,
        "email_type": et,
        "company_name": analysis.company_name,
        "job_title": analysis.job_title,
        "application_status": st,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--user-id", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=10)
    args = parser.parse_args()

    records = [json.loads(l) for l in open(args.dataset) if l.strip()]
    unlabeled = [i for i, r in enumerate(records) if not r.get("expected")]
    print(f"{len(unlabeled)}/{len(records)} records need labels")
    if not unlabeled:
        sys.exit("Nothing to label")

    email_data = [
        {"subject": records[i]["subject"], "sender": records[i]["sender"],
         "body": records[i]["body"], "date": records[i]["date"]}
        for i in unlabeled
    ]

    service = GroqAIService(user_id=args.user_id)
    analyses = service.analyze_emails_batch(email_data, batch_size=args.batch_size)
    print(f"Analyzed {len(analyses)} emails "
          f"({service.total_prompt_tokens + service.total_completion_tokens:,} tokens)")
    if service.quota_hit:
        print("WARNING: quota hit - some drafts are error fallbacks, review carefully")

    for idx, analysis in zip(unlabeled, analyses):
        records[idx]["expected"] = to_expected(analysis)
        records[idx]["label_draft"] = True

    with open(args.dataset, "w") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote draft labels to {args.dataset}")

    # Compact review file: one line per email
    base = os.path.splitext(os.path.basename(args.dataset))[0]
    review_path = os.path.join(RESULTS_DIR, f"review_{base}.txt")
    with open(review_path, "w") as f:
        for idx, analysis in zip(unlabeled, analyses):
            r = records[idx]
            exp = r["expected"]
            if exp["is_job_related"]:
                label = (f"JOB {exp['email_type']} | {exp.get('company_name')} | "
                         f"{exp.get('job_title')} | {exp.get('application_status')}")
            else:
                label = "not_job_related"
            f.write(f"{r.get('id','?')[:8]} | {r['subject'][:70]}\n    -> {label}\n")
    print(f"Review file: {review_path}")


if __name__ == "__main__":
    main()
