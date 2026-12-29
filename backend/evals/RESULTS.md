# Eval Results — SNIFF Email Extraction

Scores for Groq email classification
(`openai/gpt-oss-120b`, run via `evals/run_evals.py`).

Accuracy = % of extracted fields (is_job_related, email_type,
company_name, job_title, application_status) matching the labeled
expected values, averaged across all scored emails.

## Batching test

Same 60 emails, same pipeline — only batch size changed.

| Batch size | API calls | Tokens | Accuracy |
|-----------|-----------|--------|----------|
| 3         | 20        | 89,887 | 99.3%    |
| 10        | 6         | 80,468 | 99.3%    |

Batching 3→10: ~10.5% fewer tokens, same accuracy.

Files: `results_emails_60_batch3.json`, `results_batch10.json`

## Overall improvement

Same 60 emails, before vs after changes:

|       | Tokens | Accuracy |
|-------|--------|----------|
| Before| 95,762 | 96.7%    |
| After | 80,468 | ~99%     |

~16% fewer tokens, ~2% better accuracy.

## 193-email dataset run

- 141 of 193 emails analyzed before quota
- 199,884 tokens total (~1,418 tokens/email)
- 99.4% accuracy

File: `results_dataset_v1.json`

## Compact prompt test

Compressed instruction prompt (~39% fewer instruction tokens per call).

60-email run: 71,335 tokens, 99.3% accuracy — looked like a win.

193-email dataset run (105 of 193 emails analyzed before quota):
133,053 tokens, 97.6% accuracy vs 99.6% for the full prompt on the
same 105 emails.
The small dataset missed 3 edge cases the verbose rules were catching
(job-title inference, spam rejection, borderline recruiting emails).

**Result: not adopted — ~11% token savings cost ~2% accuracy.**
Compact prompt remains eval-only behind the `--compact` flag.

Files: `results_emails_60_batch10_compact.json`,
`results_emails_dataset_batch10_compact.json`
