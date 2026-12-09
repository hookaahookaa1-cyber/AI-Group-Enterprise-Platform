# W1 D02 EC-08 — Cross-Review Traceability Register

**Document ID:** D02-W1-EC08-XREVIEW-009  
**Date:** 2026-12-09  
**Evidence baseline:** `main` at `3bc31d4fb498a4d0c992d5b565b99506732e3515`  
**Related:** EC-08 unified producer evidence/test matrix; EC-08 decision options packet; TIA/Foundation append acknowledgement and read-back proposal; EC-12 D02 technical contract; D04 EC-12 records review; Architecture/Security EC-12 technical review; AD-040 EC-12 handoff  
**Status:** TRACEABILITY / RECONCILIATION REGISTER — DRAFT / NOT ACCEPTED

## 1. Purpose and scope

This register links the seven open EC-08 D02 decisions to the source proposals, evidence requirements, review dependencies and related cross-workstream constraints. Its purpose is to prevent an EC-08 source-specific proposal from being mistaken for an accepted cross-department contract, and to prevent EC-12 requirements from being silently imported into EC-08 without an explicit scope decision.

It is a traceability aid only. It does not select any option in the EC-08 decision packet, accept a contract, close a finding, appoint an independent reviewer or authorize implementation.

## 2. Scope boundary: EC-08 versus EC-12

### EC-08 source scope

The EC-08 append acknowledgement/read-back proposal is explicitly scoped to source action `tia.tool.invoke` and adapter `FoundationRegistryToolAuditSink`. The unified EC-08 matrix broadens source characterization across four paths:

1. TIA commercial application audit producers;
2. RFQ approval submission and its distinct EC-03 Foundation approval-request action;
3. ToolBroker and Foundation audit sink;
4. Foundation repository append boundary.

The proposal's COMMITTED / REJECTED / UNKNOWN semantics, stable transition identity, exact-event read-back and transaction-owner questions are candidate EC-08 contract topics. They remain unaccepted.

### EC-12 constraint scope

The EC-12 D02 technical contract governs Secret Access & Credential Material Lifecycle Audit. Its separate evidence streams, trusted actor/scope, intent-before-provider, provider idempotency/status, terminal ambiguity, denial preservation, historical-read and minimization requirements are relevant cross-workstream constraints where the same control objective applies.

They do **not** make EC-08's Foundation AuditEvent stream a SecretAccessAuditEvent stream, establish a shared repository/API, or authorize a bridge between streams. EC-12 Architecture/Security findings A1–A10 and AD-040 challenge criteria remain EC-12 review records; references below identify dependencies or analogous control concerns, not automatic EC-08 closure criteria.

## 3. Decision-to-evidence traceability

| EC-08 decision | EC-08 source proposal / evidence | Required evidence before decision can close | Cross-review dependency | Current disposition |
|---|---|---|---|---|
| D02-EC08-01 — Stable event identity allocation | Append/read-back proposal §§3–4; unified matrix producer mapping and ToolBroker test delta | Stable logical invocation, attempt and transition identities; versioned namespace/canonical inputs or durable pre-append allocation; retry/restart reuse; distinct start/terminal IDs; collision handling | D04 must approve identity inputs and minimization; D05 must resolve actor/action/scope binding; Architecture/Security reviews collision and trust assumptions | OPEN — options only |
| D02-EC08-02 — Immutable event equality | Append/read-back proposal §§4, 6; producer-specific provenance and test deltas | Field-by-field producer/Foundation ownership; canonical immutable projection; same-ID/same-content idempotency; same-ID/different-content conflict; null/empty/order semantics; no overwrite | D04 source-record allowlist, reason policy, sensitivity and lifecycle; Architecture/Security reviews tamper/conflict and redaction | OPEN — fields not approved |
| D02-EC08-03 — Append acknowledgement tri-state | Append/read-back proposal §5; current `append_audit()->None` source characterization; unified matrix | Typed COMMITTED / REJECTED / UNKNOWN semantics tied to exact event and selected durability boundary; append rejection, append-then-error, lost acknowledgement and rollback tests | Foundation transaction owner must be identified; D01 operational UNKNOWN handling; Architecture/Security failure semantics; no claim of independent durability | OPEN — no accepted API/receipt |
| D02-EC08-04 — Exact-event read-back and history completeness | Append/read-back proposal §6; current list filters lack dedicated exact-event/completeness contract | Exact event ID and immutable content match; authoritative absence semantics; consistency/snapshot/completeness; scope authorization; pagination and reopen/restart tests | D04 historical-read purpose/lifecycle; D05 authorization; Architecture/Security read integrity; EC-12 A7 is analogous only and does not grant EC-08 read access | OPEN — no exact-read contract |
| D02-EC08-05 — Transaction owner and commit attestation | Append/read-back proposal §5.3 and §8; current SQLite outer-transaction behavior | Standalone and nested transaction tests; append followed by outer rollback; lost commit receipt; transaction-owner identity and event-bound receipt; no premature COMMITTED | Foundation persistence owner and D01 operational recovery; D04 record atomicity/provenance; Architecture/Security common-mode review | OPEN — ownership undecided |
| D02-EC08-06 — UNKNOWN retry/reconciliation | Append/read-back proposal §7; ToolBroker start/terminal ordering characterization | Same event ID after ambiguity; authoritative read before retry; no replacement ID; adapter replay fencing; restart and incomplete-read behavior; bounded recovery ownership | D01 must define caller/operator UNKNOWN handling; Architecture/Security validates no blind retry and failure domain; AD-040 independently challenges evidence sufficiency | OPEN — no recovery protocol accepted |
| D02-EC08-07 — Denial versus append/operational failure | Unified matrix application denial tests; EC-12 D02 invariant and Architecture/Security denial findings as related constraints | Business denial remains denial when audit append fails; separate operational exception evidence; failure-isolation tests; safe caller result; no fabricated event | D01 exception/incident handling; D02 producer boundary; Architecture/Security review. EC-12 A4/A10 concern Secret/Foundation denial paths in that review's scope and must not be marked closed by EC-08 evidence | OPEN — no EC-08 closure evidence |

## 4. Cross-review conditions that remain external to EC-08 acceptance

The following conditions constrain any later EC-08 contract reconciliation but are not themselves accepted by this register:

### D04 records and knowledge remit

The EC-12 D04 review is ACCEPT-WITH-CONDITIONS within its remit. Its conditions require explicit classification/ownership, source provenance and stream separation, enforceable metadata minimization, governed historical retrieval, approved lifecycle policy and a reconciled versioned contract. Sensitivity labels, record ownership, historical-read permissions, retention, legal hold and deletion remain open. No duration, label or permission is inferred here.

For EC-08, the append proposal specifically leaves task ID, tool ID, invocation idempotency key, payload digest, optional approval reference, optional attempt ID and reason policy for D04 review. These fields must not be treated as approved merely because they appear in current source records.

### Architecture/Security EC-12 review

The EC-12 review is REVIEWED-WITH-BLOCKERS and explicitly not independent assurance. Its A1–A10 findings concern EC-12 source boundaries, trusted actor/scope, durable intent/provider status, denial preservation, provider failure mapping, UNKNOWN wrapper behavior, historical reads, common-mode failure and minimization.

Where a finding exposes a general control concern relevant to EC-08, it must be reviewed against EC-08's own source and evidence. In particular:
- EC-12 A10's Foundation scoped-denial append failure is not proof that EC-08 application denial tests pass or fail; EC-08 needs its own source-specific fault evidence.
- EC-12 A7 historical-read controls do not create an EC-08 exact-event API or grant read permission.
- EC-12 A2 trusted actor/scope findings do not approve EC-08's worker/role actor mapping.
- EC-12 A8 common-mode and independent failure-domain analysis is not satisfied by local SQLite or passing CI.

### AD-040 independent assurance

The AD-040 EC-12 handoff remains PREPARED FOR INDEPENDENT REVIEW with reviewer NOT ASSIGNED / NOT STARTED. The handoff requires independence from policy authors, technical implementers and operational operators. The assistant's preparation of D02/D01/D04 and internal Architecture/Security records does not qualify it to provide the independent assurance opinion.

This register does not appoint a reviewer, satisfy AD-040, or convert CI and documentation review into independent assurance. An independent reviewer must determine which EC-08 materials fall within the approved assurance scope and record any separate EC-08 challenge required.

## 5. Required reconciliation sequence

1. D02 reviews the seven EC-08 decisions with the accountable Foundation transaction/persistence owner and records explicit decisions; no option is inferred from this register.
2. D04 resolves EC-08 source-record field minimization, reason policy, provenance, retention and historical-read/export purpose within its remit.
3. D05 confirms the applicable actor/action/scope policy and any reserved policy decisions.
4. D01 defines operational treatment for UNKNOWN, denial-preserving audit failure, escalation and recovery without inventing response-time or retention values.
5. Architecture/Security reviews the EC-08-specific source mapping, transaction/identity/read-back contract, failure modes and cross-stream boundaries.
6. AD-040 is independently assigned under DEC-W1-001 and determines its assurance scope and evidence sufficiency; internal review authors do not substitute for this role.
7. Only after these decisions and reviews are reconciled may a versioned implementation proposal be prepared for the applicable Owner/phase approvals.

## 6. Evidence status rules

- A source observation is not a policy decision.
- A proposal or option table is not an accepted contract.
- An existing test proves only the behavior and failure boundary it actually exercises.
- A successful Project Activity Ledger check is not Final Enterprise Batch Acceptance.
- A successful D01–D09 enterprise batch is CI evidence, not D02/D04/D05 acceptance, AD-040 assurance or W1 phase closure.
- Local SQLite persistence/reopen tests do not establish independent production durability, external anchoring or complete history.
- Missing, stale, partial or non-authoritative read evidence remains UNKNOWN / NOT_PROVABLE where absence or completeness is claimed.

## 7. Governance and non-authorization

This register does not close D02, D04, D05, FND-061, A9 or Architecture/Security findings; does not establish production runtime composition; and does not authorize runtime/test-code/API/schema/migration/permission/provider/credential/key/retention/export/deployment changes, cross-stream bridges, external RFQ dispatch or outreach.

**Governance remains:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN and BLOCKING W2; W2–W7 NOT ACCEPTED; AD-040 NOT ASSIGNED / NOT STARTED.

**Status: TRACEABILITY / RECONCILIATION REGISTER — DRAFT / NOT ACCEPTED.**
