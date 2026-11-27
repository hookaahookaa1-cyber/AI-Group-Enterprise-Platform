# AI Group Enterprise Platform

Enterprise AI Group Platform — Shared Foundation, Core Systems and TIA Implementation.

## Project Scope
This repository contains the implementation baseline for the AI Group digital enterprise platform. TIA is the first business activity planned for implementation; the architecture remains multi-company and multi-business by design.

## Governing Sources
The authoritative specifications and decisions are maintained in the ChatGPT Project TIA. This repository is the source of truth for implementation code, version history, tests, and build evidence.
- Implementation Master Blueprint
- Architecture Master Register (AD-001 through AD-073)
- Master Project Specification
- AI Group Organizational & Leadership Manual
- Appendix A — TIA Expanded Business Vision

## Non-Negotiable Controls
- Holding Foundation first; TIA is built on shared foundations.
- Multi-company / multi-business boundaries and tenant isolation from the beginning.
- Provider/model agnostic integrations; configuration and secrets stay outside source code.
- No paid services, subscriptions, billing activation, or financial commitments without Owner approval.
- No commercial outreach, binding offer acceptance, purchase/sale commitment, signature, or money transfer without required approval.
- Telegram is an interaction and notification channel, never the system of record.
- Idempotency, auditability, controlled retries, and traceable evidence are mandatory.
- A written specification or code change is not evidence of successful testing or production deployment.

## Repository Layout
- docs/: governance, architecture, requirements, implementation and security records.
- src/group_foundation/: Shared Holding Foundation domain layer.
- src/platform/: Shared technical services (not started).
- src/tia/: TIA business systems (not started).
- tests/: automated unit, integration and acceptance tests.

## Current Execution Baseline
- Phase 0 — Specification & Governance Lock: Owner accepted; gate closed.
- Phase 1 — Holding Foundation: Owner accepted the gate on 2026-11-27; reference implementation and integrated acceptance evidence are recorded in the phase tracker.
- Phase 2 — Core Platform Services: in progress. Provider-neutral configuration, event outbox, idempotency, bounded retries, lease expiry and crash recovery are merged; PR and post-merge CI passed.
- Runtime, database, hosting, AI, search and browser providers: open decisions.
- No production deployment is claimed.

## Working Rules
1. Keep changes small, reviewable, and traceable to a requirement or approved decision.
2. Never commit API keys, tokens, passwords, personal secrets, or production data.
3. Use pull requests or reviewed commits for material changes.
4. Record tests and evidence; do not mark a phase complete without its gate being met.
5. Mobile-first operational access is a product requirement.
