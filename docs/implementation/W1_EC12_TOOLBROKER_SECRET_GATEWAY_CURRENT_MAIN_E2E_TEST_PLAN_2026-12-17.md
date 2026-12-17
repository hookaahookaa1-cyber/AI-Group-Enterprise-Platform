# W1 EC-12 — Current-Main ToolBroker / Secret Gateway End-to-End Test Plan

**Prepared:** 2026-12-17  
**Baseline main:** `94b127c0afa6212ff8cce8ebaab29d0af4d1054d`  
**Status:** Current-main source/test reconciliation and test design only; NOT an accepted D02 contract, implementation authorization, AD-040 assurance, W1 acceptance, or production evidence.  
**Supersedes as a working plan:** Draft PR #910 (2026-12-05). The original remains available as historical context; this record refreshes its source observations and expected outcomes.

## 1. Purpose and scope

Determine whether current focused tests jointly prove the real path:

`ToolBroker.invoke → TIAFoundationSecretGateway.retrieve_for_adapter → SecretAccessService.retrieve_jit → trusted secret-aware adapter → TIA terminal audit`.

The current tests cover the broker and gateway/service boundaries separately, but the bounded inspection did not find one test that composes the real ToolBroker, real TIAFoundationSecretGateway and real SecretAccessService together with shared observable Foundation/TIA/Secret audit and invocation-ledger state. This plan identifies that remaining integration proof without proposing runtime changes.

## 2. Current source baseline

| Component | Current-main source | Observed behavior |
|---|---|---|
| ToolBroker | `src/tia/agents/tool_broker.py`, blob `922636fe5d60788d6e612a92055cfbd76c4126f9` | Validates task/tool/effect/idempotency/payload/approval, performs fresh Foundation capability authorization before invocation-ledger claim, writes `started`, then calls the configured secret gateway before entering the adapter. |
| Secret gateway | `src/tia/agents/secret_gateway.py`, blob `68fd84b53cf0758541dffdbd0371d1630e971d13` | Requires task and role `secret.read` capability, exact Business scope, an alias registered for that Business, a fresh Foundation authorization, then the separate SecretAccess policy gate. It supplies the validated role ID and exact Business scope to SecretAccessService. |
| Secret service | `src/group_foundation/secrets.py`, blob `95530d21de77a9b40e9d72a4262631b78adc24a2` | Owns SecretAccess audit for operations that reach it. Its denial recorder preserves the access denial if denial-audit append fails; retrieval records not-found or allowed after the store read. |
| Broker tests | `tests/test_tia_tool_broker.py`, blob `6cd7a43370a41a774e6eb7f50ab605630e2e9dc2` | Exercise broker behavior with a fake secret gateway, including known pre-provider denial, invocation-ledger transition, terminal audit failure and UNKNOWN handling. |
| Gateway tests | `tests/test_tia_foundation_secret_gateway.py`, blob `380092e84ad9ba8f57acb5bfad61a83177e418cd` | Exercise the gateway with a fake Foundation authorizer and real in-memory SecretAccessService/store/policy/audit fixtures; test alias, Business, capability and Foundation denial boundaries. |
| D02 contract | `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md`, blob `a3d603cc331a9e1512954082a5346b5f1fb0347a` | Revision 1.1 remains a review-reconciliation draft, not an accepted cross-department contract or runtime authorization. A1–A10 closure remains open. |

## 3. Corrected execution and outcome semantics

1. Local ToolBroker validation and first Foundation capability authorization occur before the invocation-ledger claim and before TIA `started`.
2. The broker claims the invocation and appends TIA `started`.
3. For a secret-aware tool, the broker calls the configured gateway using the alias fixed in trusted `ToolSpec` registration, not a payload-supplied alias.
4. The gateway validates execution context, task/role capability, exact Business scope and alias-to-Business mapping; it then performs a second fresh Foundation authorization.
5. Only after that does SecretAccessService apply its separate deny-by-default policy and record the SecretAccess outcome. The adapter is entered only after retrieval succeeds.
6. **Important current-main correction to old #910:** a gateway rejection proven to occur before provider-adapter entry is represented by `ToolAdapterNotStarted`. The broker attempts to mark the invocation `not_executed` and append `not_executed_before_provider`; it preserves the original denial if either bookkeeping action fails, emitting only bounded diagnostic fields. This is no longer accurately described as every post-`started` gateway denial becoming generic `outcome_unknown`.
7. Other failures after an adapter may have been entered transition the invocation to non-replayable `outcome_unknown`; reconciliation and terminal audit are attempted independently. No blind retry is permitted.
8. SecretAccess denial-audit append failure preserves the primary denial and emits a bounded payload-free diagnostic. That does not prove durable denial-gap recovery or independent alert delivery.

## 4. Existing coverage versus the remaining integration gap

- Broker tests use a fake gateway; they prove broker handling of gateway outcomes, not the real gateway-to-SecretAccess composition.
- Gateway tests use a fake Foundation authorizer and real in-memory SecretAccess components; they prove gateway/service behavior, not broker-ledger/TIA audit ordering.
- Existing tests cover Foundation denial before SecretAccess read, unknown alias, cross-Business mismatch, missing task capability, SecretAccess policy denial, and secret-material redaction.
- Existing broker tests characterize pre-provider denial and ledger/audit failure paths using a fake gateway.
- The bounded current-main inspection did not establish one integrated test asserting the shared task/correlation/Business identity across real broker, gateway and SecretAccess components, with ordered TIA and SecretAccess records and adapter-entry count.
- All cited fixtures are in-memory/test doubles. They do not prove configured production composition, durable custody, independent failure domains, complete history, or production recovery.

## 5. Proposed deterministic integration matrix

Use real `ToolBroker`, `TIAFoundationSecretGateway` and `SecretAccessService` instances. Use only deterministic in-memory stores and test policy/authorizer doubles. No production credentials, live providers, or external calls.

| ID | Scenario | Required assertions |
|---|---|---|
| EC12-E2E-01 | First Foundation authorization denies before claim | Adapter not entered; no SecretAccess event; no TIA `started`; denial remains distinct from later gateway denial. |
| EC12-E2E-02 | Local broker validation or invocation-ledger claim rejects | Adapter not entered; no SecretAccess event; no TIA `started`; preserve exact pre-start outcome. |
| EC12-E2E-03 | TIA `started` append is unacknowledged | Gateway and adapter not entered; invocation claim retained; no fabricated SecretAccess event; replay blocked pending reconciliation. |
| EC12-E2E-04 | Gateway rejects alias, task capability, role capability or Business mismatch | TIA `started` exists; adapter not entered; SecretAccess event absent when rejection precedes SecretAccess; broker records `not_executed_before_provider` when the gateway proves pre-provider rejection. |
| EC12-E2E-05 | Second Foundation authorization denies | Same as E2E-04, with two ordered Foundation authorization attempts; no SecretAccess event is fabricated. |
| EC12-E2E-06 | SecretAccess policy denies after gateway Foundation authorization | TIA `started`; SecretAccess denied event; adapter not entered; broker terminal classification is `not_executed_before_provider`; both streams retain their own source semantics. |
| EC12-E2E-07 | SecretAccess denial audit append fails | Caller-visible denial remains; adapter not entered; bounded diagnostic contains no secret or raw exception text; test does not claim durable recovery. |
| EC12-E2E-08 | Secret version absent / store read fails | SecretAccess not-found/failure behavior is asserted separately from TIA broker classification; no successful material is delivered. |
| EC12-E2E-09 | Retrieval succeeds and adapter completes | Exactly one adapter entry; one allowed SecretAccess event; ordered TIA `started` then `completed`; result and audit metadata contain no secret bytes. |
| EC12-E2E-10 | Adapter throws after entry | Adapter entry count is one; invocation becomes non-replayable `outcome_unknown`; no automatic re-entry; SecretAccess allowed-read event is not misrepresented as provider success. |
| EC12-E2E-11 | TIA terminal audit append fails after adapter success | Invocation/adapter result and missing audit acknowledgement remain distinct; no blind re-invocation. |
| EC12-E2E-12 | Retry same idempotency identity after UNKNOWN | No automatic adapter re-entry; exact reconciliation is required; source identity and correlation remain stable. |

## 6. Cross-stream invariants

For every integration case, assert as applicable:

- Same task ID, correlation ID, exact Business scope, tool ID, idempotency key and payload digest across the records that actually carry those fields.
- First and second Foundation authorization calls are distinguishable and ordered.
- TIA `started` is not treated as proof of SecretAccess entry.
- SecretAccess records are emitted only by SecretAccessService; gateway-local denials do not fabricate SecretAccess events.
- Adapter entry count agrees with invocation-ledger state and the broker's known-not-executed versus UNKNOWN classification.
- Secret bytes, credentials, provider response bodies and raw exception text are absent from TIA/SecretAccess audit records, diagnostics and returned agent-visible results.
- Missing event or failed acknowledgement is never treated as proof of non-execution or successful append; unresolved cases remain UNKNOWN / NOT_PROVABLE.

## 7. Contract and acceptance gates

This plan does not decide or authorize:

- A final caller-facing error taxonomy or durable recording contract for every pre-start denial.
- Typed append receipts, stable cross-stream event identities, or a Foundation-to-TIA/Secret bridge.
- Production persistence, durable denial-gap recovery, independent exception/alert channels or failure-domain topology.
- Historical enumeration completeness, retention, legal hold, deletion, export or restore.
- Any new permission, provider, credential, schema, API, runtime or production activation.

The D02 EC-12 revision 1.1 contract, D01 operational handling, D04 records conditions, Architecture/Security review and reserved Owner decisions remain separate gates. W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 and TIA Production/#455 remain open/gated.

## 8. Validation record

This document is based on current-main source and test inspection at baseline `94b127c0afa6212ff8cce8ebaab29d0af4d1054d`. The source/test blob SHAs are listed in §2. This is a documentation-only refresh. No application test was run as part of preparing this document; all test cases in §5 are proposals, not passes.
