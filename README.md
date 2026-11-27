# AI Group Enterprise Platform

Enterprise AI Group Platform — Shared Foundation, Core Systems and TIA Implementation.

## Project Scope

This repository contains the implementation baseline for the AI Group digital enterprise platform. TIA is the first business activity implemented on the shared, multi-company and multi-business foundation.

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

- `docs/`: governance, architecture, requirements, implementation and security records.
- `src/group_foundation/`: Shared Holding Foundation domain and application capabilities.
- `src/platform/`: provider-neutral platform runtime and operational primitives.
- `src/tia/`: TIA request, discovery, counterparty, evidence, verification, outreach, analysis, risk and reporting modules.
- `tests/`: automated unit, integration, architecture and acceptance tests.

## Current Execution Baseline

The phase gate status below follows `docs/implementation/PHASE_TRACKER.md`, not the naming of individual feature commits.

- Phase 0 — Specification & Governance Lock: Owner accepted; gate closed.
- Phase 1 — Holding Foundation: Owner accepted; gate closed on 2026-11-27.
- Phase 2 — Core Platform Services: Owner accepted; gate closed on 2026-11-27.
- Phase 3 — Group Operating Systems: integrated provider-neutral reference modules; pending Owner gate review.
- Phase 4 — TIA Core Commercial Systems: integrated provider-neutral reference modules; pending Owner gate review. Live discovery and website providers are not connected.
- Phase 5 — TIA Outreach & Commercial Analysis: integrated reference workflow; pending Owner gate review. RFQ dispatch and external offer ingestion are not connected.
- Phase 6 — Enterprise Integration & Operational Acceptance: phase gate not started.
- Phase 7 — Day-One Launch: not started.
- Phase 8 — Expansion & Continuous Improvement: not started.

### Latest TIA implementation increment

Commit `f46b25667551d1866a23c0a9059bf0018ec044ff` (2026-11-27) adds request-scoped, business-isolated, traceable TIA report generation, including structured report records, evidence references, open items and limitations. Its GitHub Actions run [45971488312](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45971488312) completed successfully.

The commit title uses “Phase 6” to describe this feature increment. It does **not** mean the separately defined Phase 6 — Enterprise Integration & Operational Acceptance gate has started or passed.

PR #118 adds a software-level acceptance scenario spanning the trusted request-to-report path: discovery, evidence, verification, RFQ approval submission, offer intake, explicit-input commercial analysis, manual risk review and persisted report retrieval. It uses deterministic fake adapters and test values; it does not establish live commercial operation. The Phase 6 gate remains Not Started pending prerequisite gate reviews and operational acceptance evidence.

## Deferred Production and Live-Operation Work

The Phase 6 acceptance checklist and current evidence/gaps are tracked in [PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md](docs/implementation/PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md).

- Production identity provider, Owner enrollment/MFA and production API middleware.
- Production database, durable storage, hosting, backup/restore, monitoring and deployment decisions.
- Live search, company-registry, website-inspection and browser providers.
- Live FX, freight, insurance, tax/duty and customs data sources.
- Email/Telegram/WhatsApp transport, RFQ dispatch and external message/offer ingestion.
- Operational acceptance with real, authorized business data and end-to-end evidence.
- Provider quota/spend guard exists as a local reference component; it is not yet wired to live provider adapters or Foundation Owner approval verification.

No production deployment, live commercial discovery, outbound message, binding commercial commitment, paid service activation or external provider billing is claimed or authorized by the reference implementation.

## Working Rules

1. Keep changes small, reviewable, and traceable to a requirement or approved decision.
2. Never commit API keys, tokens, passwords, personal secrets, or production data.
3. Use pull requests or reviewed commits for material changes.
4. Record tests and evidence; do not mark a phase complete without its gate being met.
5. Mobile-first operational access is a product requirement.
6. Keep the phase gate tracker, README and implementation evidence synchronized.
