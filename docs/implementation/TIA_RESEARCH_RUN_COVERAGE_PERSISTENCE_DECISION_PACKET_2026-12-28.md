# TIA Research Run Coverage Persistence — Owner Decision Packet

**Date:** 28 December 2026  
**Status:** Owner-approved direction; implementation authorized under DEC-TIA-RUN-COVERAGE-001  
**Change class:** Owner-approved implementation direction for bounded operational metadata and exact subset retry. This does not authorize provider activation, new external transfer, paid use, production cutover or supplier communications.

## 1. Decision purpose

TIA can currently plan and execute a Group-governed Research Desk search and return coverage in the immediate response. The current `TIAResearchDeskRunOutcome` and `CountryDeskSearchExecution` are ephemeral. The run endpoint does not persist a server-verifiable record of which exact query cells were attempted, completed, incomplete, or not started.

A fallback-only subset disclosure preparation endpoint already exists. It binds the exact selected query IDs and payload to a separate provider-specific disclosure. However, subset execution is intentionally unavailable: the server cannot prove that the selected IDs were incomplete in a prior run. Accepting a client-supplied failure list would allow replay of completed cells and could create duplicate provider usage.

This packet isolates the minimum operational coverage record needed to safely enable exact subset retry. It is distinct from Research Lead history, the Counterparty Registry, and the D03 Evidence Registry.

## 2. Current repository-backed facts

- `TIAApplication.run_research_desk_as` and its governed search helpers return the execution and append a TIA business audit event; they do not persist Research Desk run coverage.
- The Group Search contract exposes attempted/completed/incomplete query ID sets and coverage accounting.
- The fallback subset-disclosure preparation path validates exact IDs against the current server-composed plan and creates a distinct subset payload digest.
- There is no Research Desk Run/Coverage persistent record family in the inspected TIA storage inventory.
- The TIA data-classification working matrix leaves the relevant existing TIA record families unassessed; retention/legal hold remains open; source freshness is source/field-specific and no universal TTL is approved.
- A Research Desk run linked to a TradeRequest reveals commercial sourcing intent. A public query or public source does not make that internal association public.
- The full AD-023 decision artifact was not located in the repository. This coverage ledger creates no Product/Service master and does not alter the Product/Service ownership boundary. DEC-TIA-RUN-COVERAGE-001 permits authorized Group operational use and aggregated/de-identified cross-Business metrics, while exact TradeRequest-linked run records remain under their originating Business scope.

## 3. Proposed minimum record — not yet authorized

Proposed family: `TIAResearchRunCoverage`, owned by TIA and scoped to one exact Group / optional Company / Business / TradeRequest version.

| Field | Proposed content |
|---|---|
| run_id | Server-generated immutable run identity |
| scope | Exact group_id, company_id (if present), business_id, request_id and request_version |
| plan lineage | plan_digest, search_request_payload_digest, plan/reference snapshot identifiers and versions where present |
| provider lineage | provider_id, provider_version, service_id; no credentials or account secrets |
| disclosure lineage | Exact approval_request_id, evidence_ref, approval status/expiry and approved payload digest |
| query coverage | Exact planned, attempted, completed, incomplete and not-started query ID sets; enforce disjoint/consistent sets |
| attempt outcome | Run state, provider outcome, partial-completion flag and bounded reason codes; no raw exception text |
| usage lineage | Opaque usage reservation/event references and settlement state only; amounts remain in the Group usage ledger |
| idempotency | Digest of the idempotency key plus exact request/plan/payload binding; do not store the raw key |
| timestamps | Server-observed start/completion timestamps and record version |

The coverage record MUST NOT contain raw query text, provider request/response bodies, snippets/highlights, result titles, result URLs, personal data, or copied commercial evidence. Those belong to separate policy-governed flows and are not necessary to prove which query IDs completed.

No Research Lead is created or promoted by this record. It does not create a Counterparty, DiscoveryCandidate, D03 finding, supplier capability claim, stock record, or offer.

## 4. Required invariants

1. The record is append-only by run identity; retries create a new run linked to the exact prior run.
2. Scope is exact and Business-isolated. No cross-Business or cross-Company reuse.
3. The server reconstructs the current plan and verifies request version, plan digest, selected query IDs and exact query payloads.
4. A subset retry may select only IDs recorded as incomplete in the exact prior run. Completed, not-started, unknown, or ambiguous IDs are rejected.
5. The fallback provider/service must match the separately approved subset disclosure. The full-request disclosure cannot authorize a subset.
6. The subset request receives its own payload digest, Foundation disclosure, idempotency identity, usage reservation and provider receipt verification.
7. Partial primary successes remain preserved and are never replayed by a full fallback request.
8. A timeout or ambiguous provider outcome is not treated as a failed/not-executed query. Ambiguous cells remain unresolved and are not eligible for automatic retry until reconciled.
9. Provider usage and cost evidence remains in the Group usage system; this record stores references, not duplicate amounts or invoice interpretations.
10. If storage is unavailable or not approved, the current ephemeral discovery response remains productive. No successful lead or partial coverage may be suppressed because persistence is unavailable.

## 5. Owner decisions required

The following are deliberately not inferred or assigned by this packet:

1. **Classification:** approve a class for the run-coverage record and its fields. Recommended starting proposal: `BUSINESS_CONFIDENTIAL`, because the association between a TradeRequest, selected markets and query coverage reveals commercial sourcing intent. This is a recommendation, not an approved classification.
2. **Audience and purpose — DECIDED:** exact TradeRequest-linked run records remain Business-scoped for ordinary business access. Authorized Group operational roles may use the minimum metadata for platform operations, troubleshooting, reliability, quota/cost measurement and product improvement. Aggregated/de-identified metrics may be reused across Businesses. No new provider onward disclosure is authorized.
3. **Retention/legal hold — PARTIALLY DECIDED:** do not invent a numeric TTL. Implement lifecycle hooks and a replaceable retention-policy seam; apply existing lifecycle/legal-hold controls where present. Lack of a new numeric TTL does not block the minimal operational ledger. Any statutory or contractual retention/deletion obligation remains applicable.
4. **Freshness:** approve whether run coverage is immutable operational history and how long it remains relevant to subset retry. A prior run must not be treated as retry-eligible after its plan, request version or disclosure expires.
5. **Provider/source terms:** previously approved provider choices/terms remain scoped to their exact services. Implementation must verify that the minimized metadata and opaque references do not violate the applicable terms; this is not a reason to block the ledger where the data is locally generated and no provider/source content is retained.
6. **Technical acceptance:** after policy decisions, D02 must map exact-scope read/write access, audit, transactional/outbox behavior, backup/restore and lifecycle controls, then prove them with tests.

The temporary TIA commercial Data Owner assignment does not replace the Owner's reserved classification/retention decisions or D05 policy authority.

## 6. Options

| Option | Behavior | Consequence |
|---|---|---|
| A — Keep ephemeral (safe default) | Continue discovery and return coverage in the immediate response; do not enable subset execution | No new persistence exposure; exact subset retry remains unavailable across requests/restarts |
| B — Approve minimal coverage metadata | Approve the fields and policies in §§3–5, then implement a separate TIA coverage ledger | Enables server-verifiable incomplete-cell selection without storing search content |
| C — Persist full Research Lead history | Store lead titles/URLs and potentially richer observation metadata | Larger classification, provider/source-rights, freshness, retention and access-control scope; not required for subset retry and not recommended as part of this decision |

**Disposition:** Option B is approved by DEC-TIA-RUN-COVERAGE-001. Implement the payload-free operational coverage ledger and exact subset retry. Keep Research Lead history as a separate future decision. Do not create new permissions or weaken existing trusted authorization; use current Group operational access and audit.

## 7. Acceptance plan after approval

- Migration and repository contract with immutable run IDs, exact scope, versioned payload digest, append-only attempt lineage and deterministic idempotency.
- Atomic write of the run coverage record with the relevant TIA audit/outbox protocol; never hold a database transaction open across provider I/O.
- Persist attempt intent before invocation and finalize outcome afterward. A crash between those steps must produce an explicit ambiguous/in-progress state, not a false failed result.
- Exact subset-disclosure and subset-run API endpoints bound to the prior run ID, prior run version, incomplete query IDs, current request version, exact plan/payload digest, provider/service and new idempotency key.
- Cross-Business isolation, replay, duplicate, concurrency, stale plan, expired disclosure, completed-ID rejection, ambiguous-outcome and provider partial-success tests.
- Failure of the coverage store must not hide successful immediate results; however, it must block subset retry because the server cannot prove eligibility.
- No provider account setup, credentials, activation, external calls, credit consumption, paid usage, supplier communications or production deployment is included.

## 8. Disposition

**Implementation is authorized under DEC-TIA-RUN-COVERAGE-001.** Exact per-run records remain under their originating Business scope; authorized Group operational roles and aggregated/de-identified cross-Business metrics are permitted. A numeric retention period is not invented; lifecycle hooks must be implemented. The current productive ephemeral Research Desk behavior must remain available if persistence is unavailable. This packet does not close AD-023, D03, W1, DB2-L, #1358 or production acceptance.


## 2026-12-29 implementation conformance checkpoint — exact retry provider and eligibility

The merged PR #2261 implemented persisted-run-bound retry, but its initial implementation allowed `not_started_query_ids` alongside definitively retryable failures and executed the retry through the primary provider. That behavior did not fully match §4 of this approved packet, which excludes not-started/ambiguous cells and binds the subset execution to the separately approved fallback provider/service.

The follow-up correction now being validated makes the retry set exactly the intersection of the prior run's `retryable_query_ids` and `incomplete_query_ids`, excluding completed IDs. Client-supplied IDs may select a non-empty subset of that server-derived set only. Not-started, completed, non-retryable, unknown and invented IDs are rejected. Retry disclosure preparation and execution are both bound to the configured fallback runtime, provider ID, provider version and service; the full-request disclosure cannot authorize this subset.

### Remaining implementation gap — durable attempt intent before provider I/O

Current `_persist_research_run_coverage_as` persists the TIA coverage record after provider execution. It preserves immediate results when storage is unavailable, but it does not yet write a durable `IN_PROGRESS` attempt intent before invocation. A process crash after provider invocation and before TIA coverage persistence can therefore leave no TIA run record to reconcile. The Group usage ledger remains independently authoritative, but the TIA run identity is not yet bound to a pre-invocation attempt record.

The approved §7 acceptance plan still requires:
- Persist a payload-free run/attempt intent before provider invocation.
- Finalize the attempt with bounded outcome/reason codes, query coverage, usage reservation/settlement references and exact provider-disclosure lineage.
- Preserve an explicit `IN_PROGRESS`/`UNKNOWN` state after a crash or ambiguous provider outcome; such cells are never retry-eligible until reconciled.
- Keep the run identity immutable and retry attempts linked as new run identities; preserve append-only attempt lineage.
- Continue to omit raw query text, provider request/response bodies, snippets, result titles/URLs, credentials and copied commercial evidence.
- Keep immediate discovery productive if coverage persistence is unavailable; in that case no persisted run ID is exposed and exact retry remains unavailable.

This is a follow-up implementation slice, not a reason to disable the current productive Research Desk. It must not widen data retention, create a Research Lead archive, activate providers, use paid credits, or trigger production deployment.
