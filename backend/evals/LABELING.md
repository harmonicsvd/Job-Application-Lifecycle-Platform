# Eval Dataset Labeling

`emails_raw.jsonl` contains one JSON object per line — a raw email fetched from
Gmail. Your job: fill in the `expected` field with what the *correct* analysis
is, based on the email content. These labels are the ground truth the eval
scorer compares model output against — **label what a human would decide, not
what the model currently outputs.**

## `expected` schema

```json
"expected": {
  "is_job_related": true,
  "email_type": "application_confirmation",
  "company_name": "Acme Corp",
  "job_title": "Data Scientist",
  "application_status": "Applied"
}
```

Fields:

- `is_job_related` (bool, required): true only if the email is a *response to an
  application the user submitted* — not job ads, newsletters, or "apply now" mail.
- `email_type` (required if job-related, else `"not_job_related"`):
  `application_confirmation` | `interview_invitation` | `rejection` | `offer` |
  `follow_up` | `other_job_related`
- `company_name` (string or null): the actual hiring company, not the platform
  (e.g. for a HackerRank email, the company is whoever invited you — often only
  visible in the body/signature).
- `job_title` (string or null): role applied for; null if not stated.
- `application_status` (string or null): `Applied` | `Interviewing` | `Offer` |
  `Rejected` | `Withdrawn`. Should correspond to `email_type`.

For non-job emails, the minimal valid label is:

```json
"expected": {"is_job_related": false, "email_type": "not_job_related"}
```

## Tips

- Judge each email **in isolation** — the model sees them in batches of 3, but
  your label should be correct even without inbox context.
- When unsure between two labels, pick the better one and note it — borderline
  cases are exactly what evals are for.
- ~60 emails is a good start; aim for a mix (you'll naturally get mostly
  non-job mail — that's realistic and useful).
- Keep `id` unchanged — the scorer uses it to match predictions to labels.

## After labeling

```bash
cd backend
python evals/run_evals.py            # scores model vs labels, writes baseline.json
python evals/run_evals.py --batch-size 10   # e.g. test a different batch size
```
