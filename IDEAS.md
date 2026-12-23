# Ideas — SNIFF

Brain dump of improvement ideas. Not a plan — just what and why.

## Evals & harness

- **Labeled email dataset + scoring script** — ~50 real emails with expected
  classification (type, company, status). Lets us measure accuracy instead of
  guessing when prompts/models change. *Why:* today we only notice bugs when
  they corrupt the DB (e.g. "Amazon / temporary assignment" junk entry).
- **Baseline comparison** — save last-known-good scores, fail on regressions.
  *Why:* prompt tweaks become measurable, not vibes.
- **Token telemetry per sync** — log tokens used per run. *Why:* Groq free
  tier is 200k TPD; we keep hitting the cap without knowing why.

## Cost reduction (cheap wins first)

- **Bigger Groq batch size (3 → 10)** — the ~1,500-token instruction block is
  repeated per call; fewer calls = less overhead. *Why:* ~25% token savings,
  directly delays quota exhaustion.
- **Shorter email bodies in prompt** — currently 3,000 chars (~800 tokens) per
  email. 1,500 chars is likely enough for classification. *Why:* halves content
  tokens; risk is missing context in long threads — evals would verify.
- **Record analyzed-but-skipped emails** — job ads / missing-company emails
  get re-analyzed every sync forever. A `processed_emails` table (or flag)
  would make repeat syncs nearly free. *Why:* biggest remaining token leak.

## Chat agent for dashboard

- **In-app chat bot** — users ask "what's my pipeline?", "mark Voy as
  rejected", "find the Metaview assessment email". *Why:* turns the tracker
  from a dashboard into an assistant; natural next step after sync works.
- **LLM = Groq with tool calling** — reuse each user's own API key (BYOK,
  zero cost to us). *Why:* consistent with current architecture, no new
  billing surface.
- **Tools = thin wrappers over existing services** — `list_applications`,
  `update_status`, `search_gmail`, `trigger_sync`. *Why:* ~80% already exists
  in `GmailService` + API layer.
- **MCP server (optional layer)** — expose Gmail + dashboard tools via MCP so
  the same agent works with Claude/ChatGPT/external clients later. *Why:*
  portability; adds a protocol hop + another process, so only if we outgrow
  in-app tools.
- **Write actions need confirmation** — status updates are safe; deletes and
  bulk changes should require explicit user confirmation in chat. *Why:*
  agent mistakes on writes are worse than read-only wrong answers.

## Matching improvements (the "agentic-lite" middle ground)

- **One-shot LLM matching pass** — after classification, send the ~15
  job-related results + existing applications to the model ONCE per sync:
  "which of these match existing applications, and what status?". Replaces
  fuzzy SequenceMatcher + 4-tier SQL cascade with reasoning, for ~5-10k
  tokens total. *Why:* fixes the duplicate/mismatch bug class at ~2% of
  full-agent cost.
- **Keep deterministic guardrails** — status hierarchy, gmail_message_id
  dedup, quota budgets stay as code, not prompts. *Why:* LLMs are bad at
  "never regress status" invariants; code enforces them for free.

## Open questions

- Paid Groq tier vs. staying free — determines how much agentic we can afford.
- Local model via existing `ollama_service.py` — removes token cost entirely
  but needs a decent GPU/host.
- Server-side pagination vs. fetching all jobs — revisit if user count grows.
