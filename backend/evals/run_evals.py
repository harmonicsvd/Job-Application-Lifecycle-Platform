"""
Score Groq email analysis against the hand-labeled eval dataset.

Reads evals/emails_raw.jsonl (each line has an "expected" block), runs the
same analyze_emails_batch path the sync uses, and reports per-field accuracy.
Writes results to evals/results_<batch_size>.json for comparison over time.

Usage (from backend/, conda env job-tracker):

    python evals/run_evals.py                      # batch size 3 (prod default)
    python evals/run_evals.py --batch-size 10      # test larger batches
    python evals/run_evals.py --user-id 6          # which user's Groq key

Cost: ~60 emails x ~1,600 tokens = ~80-100k Groq tokens per run.
Check remaining TPD before running (see docs/token-baseline.md).
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env BEFORE importing app modules - encryption.py reads env vars at
# import time, before groq_service's own load_dotenv would run.
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from app.utils.ipv4 import force_ipv4

force_ipv4()

from app.services.groq_service import GroqAIService

DATASET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails_raw.jsonl")
RESULTS_DIR = os.path.dirname(os.path.abspath(__file__))

# Classification fields are always scored. Extraction fields are only scored
# when the email is job-related - predicting a company name on a job ad is
# harmless (the processor ignores non-job emails) and shouldn't count as error.
CLASSIFICATION_FIELDS = ["is_job_related", "email_type"]
EXTRACTION_FIELDS = ["company_name", "job_title", "application_status"]
SCORED_FIELDS = CLASSIFICATION_FIELDS + EXTRACTION_FIELDS


def norm(value):
    """Normalize a field value for comparison."""
    if value is None:
        return None
    if hasattr(value, "value"):  # Enum
        value = value.value
    return str(value).strip().lower() or None


def score_field(expected, predicted):
    e, p = norm(expected), norm(predicted)
    if e is None and p is None:
        return True
    if e is None or p is None:
        return False
    # company/title: allow substring containment either way ("SAP" vs "SAP SE")
    if e in p or p in e:
        return True
    return e == p


def main():
    parser = argparse.ArgumentParser(description="Run eval dataset through Groq analysis")
    parser.add_argument("--batch-size", type=int, default=3, help="Groq sub-batch size (default: 3)")
    parser.add_argument("--user-id", type=int, default=6, help="User whose Groq key to use")
    parser.add_argument("--dataset", default=DATASET_PATH, help="Path to labeled JSONL")
    parser.add_argument("--body-limit", type=int, default=None,
                        help="Truncate email bodies to N chars before analysis (default: service's own limit)")
    parser.add_argument("--compact", action="store_true",
                        help="Use the compressed instruction prompt")
    args = parser.parse_args()

    records = [json.loads(l) for l in open(args.dataset) if l.strip()]
    labeled = [r for r in records if r.get("expected")]
    print(f"Loaded {len(labeled)} labeled emails from {args.dataset}")
    if not labeled:
        sys.exit("No labeled emails found - fill in 'expected' fields first (see LABELING.md)")

    email_data = [
        {
            "subject": r["subject"],
            "sender": r["sender"],
            "body": r["body"][:args.body_limit] if args.body_limit else r["body"],
            "date": r["date"],
        }
        for r in labeled
    ]

    service = GroqAIService(user_id=args.user_id)
    service.compact_prompt = args.compact
    print(f"Analyzing with batch_size={args.batch_size}{' + compact prompt' if args.compact else ''} ...")
    analyses = service.analyze_emails_batch(email_data, batch_size=args.batch_size)

    if service.quota_hit:
        print("WARNING: Groq quota exhausted mid-run - results are partial")

    # Persist raw predictions immediately - scoring bugs must never burn tokens.
    # Include dataset name so runs on different datasets don't overwrite each other.
    dataset_tag = os.path.splitext(os.path.basename(args.dataset))[0]
    variant_tag = (f"_bl{args.body_limit}" if args.body_limit else "") + ("_compact" if args.compact else "")
    raw_path = os.path.join(RESULTS_DIR, f"predictions_{dataset_tag}_batch{args.batch_size}{variant_tag}.json")
    with open(raw_path, "w") as f:
        json.dump([
            {
                "id": rec.get("id"),
                "subject": rec["subject"],
                "expected": rec["expected"],
                "predicted": (a.model_dump() if hasattr(a, "model_dump") else a.dict()),
            }
            for rec, a in zip(labeled, analyses)
        ], f, indent=2, ensure_ascii=False, default=str)
    print(f"Saved raw predictions to {raw_path}")

    # Score
    field_stats = {f: {"correct": 0, "total": 0} for f in SCORED_FIELDS}
    mismatches = []
    all_predictions = []

    for rec, analysis in zip(labeled, analyses):
        exp = rec["expected"]
        pred = analysis.model_dump() if hasattr(analysis, "model_dump") else analysis.dict()
        all_predictions.append({
            "id": rec.get("id"),
            "subject": rec["subject"],
            "expected": exp,
            "predicted": {f: pred.get(f) for f in SCORED_FIELDS},
        })

        fields_to_score = CLASSIFICATION_FIELDS + (
            EXTRACTION_FIELDS if exp.get("is_job_related") else []
        )
        row = {"subject": rec["subject"][:60], "expected": exp, "predicted": {f: pred.get(f) for f in SCORED_FIELDS}, "scored_fields": fields_to_score}
        all_ok = True
        for field in fields_to_score:
            field_stats[field]["total"] += 1
            ok = score_field(exp.get(field), pred.get(field))
            if ok:
                field_stats[field]["correct"] += 1
            else:
                all_ok = False
        if not all_ok:
            mismatches.append(row)

    print("\n=== RESULTS ===")
    for field, s in field_stats.items():
        acc = s["correct"] / s["total"] * 100 if s["total"] else 0
        print(f"  {field:20s} {s['correct']:3d}/{s['total']}  {acc:5.1f}%")

    overall = sum(s["correct"] for s in field_stats.values()) / sum(s["total"] for s in field_stats.values()) * 100
    tokens = service.total_prompt_tokens + service.total_completion_tokens
    print(f"\n  Overall field accuracy: {overall:.1f}%")
    print(f"  Tokens used: {tokens:,} ({service.total_prompt_tokens:,} prompt + {service.total_completion_tokens:,} completion)")
    print(f"  Emails analyzed: {len(analyses)}/{len(labeled)}")

    if mismatches:
        print(f"\n=== {len(mismatches)} MISMATCHES ===")
        for m in mismatches:
            print(f"  - {m['subject']}")
            for f in m["scored_fields"]:
                e, p = norm(m["expected"].get(f)), norm(m["predicted"].get(f))
                if not score_field(m["expected"].get(f), m["predicted"].get(f)):
                    print(f"      {f}: expected={e}  predicted={p}")

    out = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "batch_size": args.batch_size,
        "body_limit": args.body_limit,
        "model": service.model,
        "emails": len(analyses),
        "tokens": tokens,
        "field_accuracy": {f: s["correct"] / s["total"] for f in SCORED_FIELDS},
        "overall_accuracy": overall / 100,
        "mismatches": mismatches,
        "predictions": all_predictions,
    }
    out_path = os.path.join(RESULTS_DIR, f"results_{dataset_tag}_batch{args.batch_size}{variant_tag}.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
