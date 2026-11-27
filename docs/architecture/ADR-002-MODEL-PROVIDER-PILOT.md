# ADR-002: Initial TIA Model Provider Pilot

**Status:** Proposed — Owner decision required.  
**Date:** 2026-11-27  
**Scope:** First controlled model-provider pilot for TIA role execution.  
**Non-scope:** Production activation, billing authorization, provider credentials, search/browser providers, embeddings or vector storage.

## Context

The provider-neutral runtime is now implemented: seven versioned role prompts, a ModelAdapter contract, structured ModelResponse, output-validation interface and usage metadata. No provider SDK or credential is connected. The Master Project Spec lists Gemini API among technology candidates, not as a final provider commitment.

The first provider must be evaluated on the actual TIA tasks: multilingual B2B extraction and drafting, discovery-candidate classification, evidence-aware verification, structured output reliability, latency, tool integration through the platform Tool Broker, data handling and total cost.

## Current official price and data-handling snapshot

Prices below are published USD per 1 million text tokens, checked 2026-11-27. They are list prices, not a cost forecast. Context size, caching, reasoning tokens, batch/priority tiers, tools and provider terms can change the actual bill.

| Candidate model | Input / output | Relevant capability | Data-handling note |
|---|---:|---|---|
| OpenAI GPT-6.2 Sol | $2 / $10 | Structured Outputs with strict JSON Schema and function calling; Responses API tools | API data is not used for training by default. Abuse-monitoring logs may retain content up to 30 days by default; ZDR/Modified Abuse Monitoring require eligibility and approval. |
| Google Gemini 3 Flash Preview | $0.50 / $3 | Low-cost general model; Gemini Search grounding has a separate request allowance/charge | Free-tier data may be used to improve products; paid-tier data is marked not used for product improvement. Use paid tier only for confidential commercial data, subject to legal/security review. |
| Google Gemini 3.1 Pro Preview | $2 / $12 for prompts up to 200K tokens | Higher-tier multimodal and agentic model | Paid tier is marked not used to improve products; free tier is unavailable for this model. |
| Anthropic Claude Sonnet 5.5 | $2 / $10 | Structured JSON outputs and strict tool-use schemas | Anthropic states prompts/outputs are not retained by default where storage is unnecessary and are not used for training without express permission; model-specific Covered Model exceptions and feature retention must be checked. |
| Anthropic Claude Haiku 5.5 | $0.10 / $0.50 for prompts up to 100K | High-volume extraction, classification and routing | Same Anthropic API retention framework; verify exact model and feature coverage before real data. |

Official sources:
- OpenAI model catalogue and pricing: https://developers.openai.com/api/docs/models
- OpenAI Structured Outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- OpenAI API data controls: https://developers.openai.com/api/docs/guides/your-data
- Google Gemini API pricing and data-use table: https://ai.google.dev/gemini-api/docs/pricing
- Anthropic model pricing: https://platform.claude.com/docs/en/about-claude/pricing
- Anthropic structured outputs: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
- Anthropic API data retention: https://platform.claude.com/docs/en/manage-claude/api-and-data-retention

## Recommendation

Recommend a limited, controlled evaluation of **OpenAI GPT-6.2 Sol** as the first candidate, with **Gemini 3 Flash Preview** as the lower-cost comparator and **Claude Sonnet 5.5** as the alternative quality/privacy comparator.

This is a pilot recommendation, not a claim that GPT-6.2 Sol is objectively best. No model-quality benchmark has yet been run against TIA's evaluation set. The selection should be confirmed only after the same anonymized/synthetic cases are scored for factual accuracy, schema compliance, evidence discipline, Arabic/English business writing, latency and cost per accepted task.

## Required controls for any pilot

1. No free-tier Gemini requests with confidential buyer, supplier, quotation or personal data.
2. Use synthetic or anonymized evaluation data first; do not upload real confidential documents until provider terms and data handling are approved.
3. Keep all model-generated tool calls disabled in the initial model adapter. Any future tool operation must pass through the platform Tool Broker.
4. Do not enable automatic provider fallback or multi-provider routing until usage metering and a hard Owner-approved spend policy are enforced.
5. Use stateless request settings where supported, minimize prompt content, and avoid sending credentials, secrets or unnecessary personal data.
6. Record provider/model version, token usage, latency, structured-output validity and evaluation result for each pilot task.
7. No external commercial messages, offer acceptance or binding commitments are enabled by provider selection.

## Decision required

Owner must choose the first provider/model candidate for the controlled evaluation. A separate explicit approval is still required for any paid API activation and a defined spend ceiling. This ADR itself authorizes neither billing nor provider activation.

## Consequences

- The provider-neutral ModelAdapter and PromptRegistry remain the platform boundary.
- The selected provider is a replaceable adapter, not an architectural dependency for TIA or AI Group.
- A second provider may be added later only when measured quality, resilience or cost benefits justify the operational complexity.
- Provider choice will not change agent roles, tool permissions, evidence requirements or Owner approval gates.

---
**Decision status remains Proposed until the Owner explicitly selects a pilot candidate.**