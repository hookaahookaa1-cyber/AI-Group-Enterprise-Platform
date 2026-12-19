# TIA WP-2 / WP-3 Owner Decision Pack

> **Superseded for O-1, O-2 and O-3:** These are routine internal conceptual/domain decisions and were decided under Owner-delegated interim role substitution by `DEC-TIA-WP3-INTAKE-001` (2026-12-19). Do not route them back to the Owner as pending questions. O-4 describes existing authority boundaries; it is not a request for the Owner to staff or simulate departments. See [delegated decision record](DEC-TIA-WP3-INTAKE-001_DELEGATED_SIGNAL_BOUNDARY_DECISION_2026-12-19.md). Genuine professional, Owner-reserved, W1 and production gates remain in force.

**Date:** 2026-12-18  
**Status:** Historical decision-request artifact — superseded as stated above  
**Related work:** WP-2 Counterparty Capability Network; WP-3 Opportunity / Signal Intake; PR #1696

## Purpose

This pack originally isolated business-boundary questions for Owner review. It remains as historical context for the questions and alternatives, but its O-1/O-2/O-3 response fields are no longer open requests to the Owner.

The repository review indicated that current TIA discovery is request-led: discovery candidates are tied to a TradeRequest in discovery. Existing Offer records represent quote snapshots. D07's OpportunityRecord is the established Group opportunity lifecycle, with evidence and stage controls. None of these is a semantically safe home for a capability-led signal whose buyer, demand, or problem may be unknown.

## Decision disposition

- **O-1 — Record boundary:** Option A selected conceptually: a separate bounded TIAIntakeSignal, with TIA as its conceptual system of record. No runtime class/table/schema/API/migration/persistence is authorized.
- **O-2 — Permitted meaning:** the signal is a research lead only. It is not proof of demand, qualified opportunity, capability, stock, ownership, custody, legal authority, licence, eligibility, live capacity, availability or willingness to transact.
- **O-3 — D07 boundary:** D07 OpportunityRecord remains the canonical Group opportunity identity/lifecycle. No automatic creation, promotion, merge, synchronization or stage advancement from a TIA signal.
- **O-4 — Authority boundaries:** preserve EMP-001 commercial data ownership, D01 workflow stewardship, D03 source/evidence stewardship, D05 legal/governance policy, D06 financial stewardship, D07 canonical opportunity ownership and D02 technical custody under W1. The assistant performs interim role substitution for routine internal decisions under DEC-AUTH-004; this is not independent assurance or professional sign-off.

## Non-negotiable exclusions

This record authorizes none of the following:
- Runtime model/schema or database migration; API, matcher, ranking, permission, workflow, or production changes.
- New provider, paid service, credentials, external data transfer, or expanded source access.
- Automated classification, retention/deletion, opportunity creation/promotion, or capability/availability inference.
- Outreach, supplier contact, RFQ, procurement, negotiation, external commitment, or paid usage.
- Bypassing branch protection, reviews, D03 provenance/jurisdiction evidence, D05 policy, or D02/W1 controls.

Unknown, conflicting, stale, unsupported, or unquantified information remains **UNKNOWN**; absence of evidence must not be converted into a negative or positive assertion.

## Current gate status

- W1 / #521: OPEN and blocking runtime persistence/activation.
- TIA DB2-L / #1358: OPEN.
- WP-2 / WP-3 acceptance evidence: not passed.
- PR #1696: Draft, open, unmerged.
- This artifact is historical decision context; the operative conceptual decision is DEC-TIA-WP3-INTAKE-001.


## 11. Current implementation disposition — 2026-12-19

The WP-2/WP-3 pure-domain slice is now merged in PR #1696 as `8feccc7d0489df8dac52e3c13485a0c72b828c62`.

The merged package contains six bounded counterparty capability families, source-preserving dimensions/geography, exact-scope in-memory capability/evidence checks, separate TIAIntakeSignal and hypothesis records, a pure intake lifecycle transition function, and in-memory reference validation. Self-review also added fail-closed invariants for direct-counterparty origin identity/evidence, hypothesis evidence membership, capability-assertion evidence membership, and direct construction of lifecycle transition intents.

Exact-head TIA Operational Acceptance run `50433966570`: **157 passed, 1 warning**. W1 D05 AST run `50433966613`, TIA DB2-L AST run `50433966730`, Final Enterprise Batch/D01-D09 run `50433966610`, and Project Activity Ledger run `50433966581`: SUCCESS.

This is a pure, non-persistent domain slice. WP-2/WP-3 package acceptance, CAP-001–CAP-024 acceptance, D07 association integration, service authorization, persistence, durable audit, W1/#521, DB2-L/#1358 and production/#455 remain open/gated.
