# Token Usage Baseline

Measured cost of running Gmail → Groq email analysis syncs, used as the
"before" reference for any future optimization (batch size, prompt changes,
model swaps).

Groq free tier limit: **200,000 tokens/day (TPD)** on `openai/gpt-oss-120b`.

## Run 1 — Daily sync (2026-12-23, small)

Settings: `days_back=1`, `max_results=100`

| Metric | Value |
|---|---|
| Emails fetched | 59 |
| Skipped (already processed) | 7 |
| Emails analyzed | 52 |
| Groq API calls | 18 (batches of 3) |
| Prompt tokens | 70,439 |
| Completion tokens | 12,058 |
| **Total tokens** | **~82,500** |
| Job-related found / saved | 12 / 9 |

## Run 2 — Big backfill (2026-12-23, hit quota)

Settings: `days_back=81`, `max_results=501`

| Metric | Value |
|---|---|
| Emails fetched | 120 (of 501 requested) |
| Skipped (already processed) | 22 |
| Emails analyzed | 119 |
| Groq API calls | ~44 before quota stopped it |
| Prompt tokens | ~169,800 |
| Completion tokens | ~26,200 |
| **Total tokens** | **~196,000 → hit 200k TPD cap** |
| Job-related found / saved | 11 / 7 (partial) |

Groq rejected the next call with `429: Used 196,185 / 200,000`, so the sync
stopped cleanly and reported a partial result. The 119 analyzed emails were
saved to `processed_emails`, so re-running the same sync **resumes where it
left off** — no re-analysis, no wasted tokens.

## Key numbers

- **~1,600 tokens per email analyzed** (1,586 in run 1, ~1,647 in run 2)
- **~41% of daily quota** for a normal daily sync (~82k of 200k)
- **~98% of daily quota** for a 119-email backfill — big syncs need multiple
  days or a paid tier
- **Instruction overhead ≈ 33–34% of prompt tokens** — every Groq call
  repeats ~1,500 tokens of prompt instructions. With batch size 3, that's
  ~500 tokens of overhead per email.

## What this means

1. **Daily syncs fit comfortably** on the free tier as long as inbox volume
   stays moderate (~50–100 new emails/day).
2. **Backfills self-heal across days.** Because analyzed emails are recorded
   in `processed_emails`, re-running a big sync skips finished work and
   continues — a 500-email backfill finishes in ~4 daily-quota chunks
   automatically.
3. **Batch size is the biggest cost lever.** Going from batch size 3 → 10
   would cut instruction overhead roughly in half, saving ~30%+ of total
   tokens per sync. Needs accuracy verification before shipping.
4. **TPM throttling is visible** — later batches in run 2 showed ~60s gaps
   between calls as Groq rate-limited requests per minute. Slower but not
   broken.

## Open questions

- Does a larger Groq batch size (e.g. 8–10 emails per call) hurt extraction
  accuracy? → needs the eval dataset to measure.
- How much can the prompt instructions be trimmed without losing accuracy?
- Should per-sync token totals be persisted in a `sync_runs` DB table so
  cost history is queryable instead of living only in logs?
