# Official Model Research Sources

**Reviewed:** 2026-11-27  
**Purpose:** Initial public documentation allowlist for AI Group model-catalogue and pricing research.

This list records authoritative provider documentation entry points only. It does not claim that a model has been evaluated, selected, approved, or activated. No model IDs, prices, privacy terms, or capability claims are copied into the runtime catalogue by this list.

## Source allowlist

| Provider | Source category | Official source | Registry source ID |
|---|---|---|---|
| Google | Model catalogue | https://aistudio.google.com/docs/models | `google-gemini-model-catalog` |
| Google | API pricing | https://aistudio.google.com/docs/pricing | `google-gemini-api-pricing` |
| OpenAI | API model catalogue | https://developers.openai.com/api/docs/models | `openai-api-model-catalog` |
| OpenAI | API pricing | https://platform.openai.com/pricing | `openai-api-pricing` |
| Anthropic | Claude model overview | https://platform.claude.com/docs/en/about-claude/models/overview | `anthropic-claude-model-catalog` |
| Anthropic | Claude API pricing | https://platform.claude.com/docs/en/about-claude/pricing | `anthropic-claude-api-pricing` |

## Fetching boundary

The implementation uses an exact hostname allowlist:

- `aistudio.google.com`
- `developers.openai.com`
- `platform.openai.com`
- `platform.claude.com`

The fetcher requires HTTPS, rejects embedded URL credentials and non-standard ports, and rejects redirects to hosts outside the same allowlist. It applies a timeout and response-size ceiling, accepts only HTML, JSON, plain text, or Markdown content types, and uses conditional requests when a prior ETag or Last-Modified validator is available.

Raw page bodies are not persisted. A successful check stores a content hash, source revision/validator, response type, and byte count. A 304 response is accepted only when a prior successful observation exists. Failed fetches are stored as bounded failure codes rather than raw exception text.

## Initial schedule defaults

The source definitions use a 24-hour check interval and a 48-hour freshness window. These are conservative engineering defaults for the initial research workflow, not provider guarantees or a claim that the sources are already being polled.

Registering source definitions does not create schedules or start a worker. Schedule creation and the supervised runtime cycle remain explicit operations. No general web crawler, provider inference API, credential, paid feed, or model-route activation is included.


## One-shot runner

The package exposes `ai-group-model-research` as a one-shot command. It does not run a background loop.

- Set `AI_GROUP_DATABASE_PATH` to the persistent platform SQLite database.
- Run `ai-group-model-research` to register source definitions and recurring schedules without making HTTP requests.
- A supervised scheduler may invoke `AI_GROUP_MODEL_RESEARCH_ENABLED=true ai-group-model-research --execute` to execute one bounded due-work cycle.
- The command exits after one cycle. An OS scheduler or process supervisor controls repetition, logging, restart, and alerting.

The execute gate is intentionally separate from source registration. No command was run against a production database as part of this change.
