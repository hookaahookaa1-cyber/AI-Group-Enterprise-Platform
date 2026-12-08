# W1 D02 EC-12 Secret Access & Credential Material Lifecycle Exact Source Mapping — 2026-12-07

**Policy basis:** D05-W1-EC12-001 (APPROVED standalone policy class).  
**Technical basis:** D02-W1-EC12-001 v1.1 review-reconciliation draft; D01-W1-EC12-001; D04-W1-EC12-001; ARCHSEC-W1-EC12-001.  
**Disposition:** Exact source mapping and implementation gap record only. D02 cross-department contract remains not accepted; runtime implementation and production use remain gated.

## 1. Policy and source boundaries

EC-12 is a standalone Secret Access & Credential Material Lifecycle Audit class. It covers attributable attempts/outcomes for staging/write, activation, retrieval/read, version listing, retirement, authorization denial, not-found, provider failure and audit-evidence failure/uncertain outcome.

Three distinct evidence sources must remain separate:
1. **TIA gateway / application and ToolBroker audit:** local task/capability/role-capability/alias/Business-scope rejection and ToolBroker execution lifecycle.
2. **Foundation authorization/audit:** Foundation workload identity, assignment and permission decisions made before SecretAccessService.
3. **SecretAccessAuditEvent:** requests that actually reach SecretAccessService, including its own SecretAccessPolicy denial and provider/service outcomes.

A pre-service rejection must not be fabricated as SecretAccessAuditEvent. A ToolBroker `started` or `outcome_unknown` event is not a SecretAccessAuditEvent and does not prove a SecretAccessService operation occurred. Cross-source correlation is allowed only with trusted source-provided identifiers; no source events are merged or double-counted. Where exact source coverage or enumeration is not proven, preserve UNKNOWN / NOT_PROVABLE.

## 2. Current event model and port

Current `SecretAccessAuditEvent` fields:
- `actor_id`
- `secret_id`
- `scope_key`
- `action`
- `outcome`
- optional `version_id`
- `occurred_at`

It has no stable `event_id`, `stream_id`, `sequence`, `schema_version`, `operation_id`, `correlation_id` or `causation_id`. `SecretAuditPort` exposes only `record(event) -> None`; it has no typed COMMITTED/REJECTED/UNKNOWN acknowledgement, same-identity lookup, read-only enumeration, snapshot, page/cursor or terminal-completeness proof. `InMemorySecretAuditStore` appends to a public in-memory list and is explicitly test/development only.

The existing event's `outcome` is a mixture of operation result labels (staged, active, not_found, allowed, retired, denied). It must not be silently reinterpreted as the future D02-separated `operation_outcome` and audit-append outcome. Any migration requires an explicit compatibility map and preservation of original provenance.

## 3. Exact SecretAccessService source/action/outcome mapping

| Source callsite | Current event | Current ordering / result | Exact gap |
|---|---|---|---|
| `SecretAccessService._authorize` | action supplied by caller; outcome `denied`; no version | Scope mismatch or policy denial calls `audit.record(denied)` before raising `AccessDeniedError`. | If append fails, sink exception replaces denial (F-02). No separate typed audit outcome or governed exception path in this service. |
| `put_version` | `secret.write / staged`, returned version ID | Authorizes, calls provider `put_version`, then records staged. | Provider mutation precedes audit append; append failure leaves staged version and raises audit exception (F-01). No stable operation identity/status resolution. |
| `activate_version` | `secret.activate / active`, requested version ID | Authorizes, calls provider activation, then records active. | Active version may have changed before append failure; no same-identity status resolution. |
| `retrieve_jit` success | `secret.read / allowed`, returned version ID | Authorizes, retrieves active material, records allowed, then returns material. | Read has already occurred if append fails; caller receives sink exception, not typed internal UNKNOWN. Material is not returned when append raises, but provider access happened. |
| `retrieve_jit` not found | `secret.read / not_found`, no version | Catches `RecordNotFoundError`, records not_found, re-raises. | If not-found append fails, audit exception can replace provider not-found. Other provider exceptions are not normalized/recorded. |
| `list_versions` | `secret.list_versions / allowed`, no version | Authorizes using `secret.read`, lists provider versions, then records allowed. | No not-found/provider-failure event normalization; append failure follows successful listing. |
| `retire_version` | `secret.retire / retired`, requested version ID | Authorizes, retires provider version, then records retired. | Retirement may have taken effect before append failure; no stable operation identity/status resolution. |

The service has no explicit provider-failure handling for read, write, activate, list or retire other than the not-found read branch. No raw exception text should be introduced into any future event or operational exception.

## 4. TIA gateway and upstream denial mapping

| Boundary | Current behavior | Evidence status / disposition |
|---|---|---|
| Invalid execution context / empty alias | Gateway raises `TIASecretAccessDenied` before Foundation or Secret service | No Secret event; current source does not itself append a TIA audit event. Exact authoritative local-denial source is not proven. |
| Missing task capability / role capability | Gateway raises before Foundation and Secret service | No Secret event; TIA local audit mapping not proven by this gateway. |
| Missing Business scope / unregistered alias / cross-Business alias | Exact Business scope and static alias mapping are checked before Foundation | No Secret event; TIA local audit mapping not proven by this gateway. |
| Foundation workload identity/assignment/permission denial | Gateway calls fresh `ToolCapabilityAuthorizer`; exception is wrapped as generic `TIASecretAccessDenied` before SecretAccessService | Foundation is authoritative for its own decision. Existing gateway test proves no Secret event and no provider read. Exact Foundation event callsite/durable coverage must be evidenced separately. |
| SecretAccessPolicy denial | Reached SecretAccessService after Foundation allow; Secret service attempts `secret.read / denied` | Secret stream owns this denial. Its audit append failure currently replaces AccessDeniedError. |
| ToolBroker pre-start checks | Task lease/fence, unregistered tool, missing capability, disallowed effect class, invalid idempotency/payload, missing approval/verifier, unexpected approval, missing adapter reject before TIA `started` event | Characterization shows no TIA invocation row/event and no adapter entry for these branches. No authoritative audit source for every branch is demonstrated; retain UNKNOWN / NOT_PROVABLE until exact source mapping is established. |
| ToolBroker post-start Foundation denial | TIA ToolBroker records `started` then `outcome_unknown`; no SecretAccessService event | Distinct TIA execution evidence, not a Secret denial event. Preserve separate sources and no double-counting. |

The TIA gateway derives SecretAccessContext principal from validated role ID and Business scope from the task's structured scope, after fresh Foundation authorization; the SecretAccessPolicy is a second deny-by-default gate. This is current composition evidence, not approval of a future actor schema or permission grant. Trusted actor reference, role/assignment linkage, exact scope and correlation provenance remain contract closure conditions.

## 5. Failure and test characterization

### F-01 — post-mutation audit append failure

Inspected `tests/test_secret_provider.py`:
- `test_put_version_persists_provider_mutation_when_audit_append_fails`
- `test_activate_version_persists_provider_mutation_when_audit_append_fails`
- `test_retire_version_persists_provider_mutation_when_audit_append_fails`

Each test injects an unavailable audit sink after the in-memory provider mutation and proves the mutation remains visible while the caller receives the sink exception. These are useful ordering/ambiguity characterizations, not production-provider or idempotency/status evidence.

### F-02 — denial append failure

Inspected `test_denial_audit_append_failure_replaces_access_denied`: it explicitly proves the audit exception replaces `AccessDeniedError`, while provider read count remains zero. This is a direct conflict with D05 and D01's denial-preservation rule.

### Read / secret-material handling

Inspected `test_allowed_retrieval_audit_append_failure_hides_material_after_store_read`: provider read occurs, audit append fails, caller gets the append exception, and the secret material is not returned or present in the exception/event representation. The service still lacks a typed UNKNOWN result for the read/audit boundary.

### Gateway and broker integration

Inspected `tests/test_tia_foundation_secret_gateway.py` and `tests/test_tia_ec12_broker_gateway_integration_probes.py`:
- Fresh Foundation check and second SecretAccessPolicy gate are both exercised.
- Foundation denial before SecretAccessService leaves Secret audit empty.
- Unknown alias, cross-Business reference and missing task capability are rejected before Secret event/provider access.
- Secret policy denial is recorded in Secret stream; ToolBroker separately records started/outcome_unknown.
- Successful retrieval completes distinct TIA and Secret event streams without secret bytes in event repr.
- Adapter failure after retrieval becomes non-replayable TIA outcome_unknown.
- Terminal TIA audit append acknowledgement loss after adapter entry leaves invocation ledger completed; cached replay returns result without second adapter invocation, while the audit acknowledgement ambiguity remains unresolved.
- Tests use in-memory audit/policy/store and SQLite in-memory invocation ledger; they do not prove production durability or independent failure domains.

The focused tests were inspected, not executed in this mapping.

## 6. D02/D01/D04/Architecture-Security closure reconciliation

1. **D02 identity and append:** stable event/stream/sequence/schema and operation identity; typed COMMITTED/REJECTED/UNKNOWN append receipt; same-identity lookup and idempotent append semantics.
2. **F-01:** durable intent before sensitive mutation, provider idempotency/status guarantee, terminal append semantics, UNKNOWN preservation, same-identity status resolution and fault tests per mutation. Do not assume intent alone closes the crash window.
3. **F-02:** denial remains denial even if denial-event append fails; bounded exception record via a separately governed channel; separately test exception-channel failure. No fail-open and no fabricated Secret event for pre-service denials.
4. **F-03:** per-operation normalized provider-failure/unknown taxonomy for write, activate, read, list and retire; redact raw exceptions/provider bodies and never infer no effect where effect is uncertain.
5. **F-04/A1:** map every TIA-local pre-service rejection to its authoritative existing TIA source, or retain UNKNOWN / NOT_PROVABLE. Foundation denials remain Foundation-owned. No duplicate/fabricated SecretAccessAuditEvent.
6. **A10 Foundation denial preservation:** the Architecture/Security review also identifies Foundation `ScopedAccessControl._audit_scope_denial` append failure as able to replace the intended denial. This is a separate Foundation issue and must not be misclassified as a SecretAccessService event.
7. **A2 actor/scope:** trusted workload/assignment/role binding, exact Business/resource scope and trusted correlation source; task payload never supplies authority.
8. **A6 caller result:** separate caller-safe error mapping from internal operation/audit state. A sink failure is not an authorization denial or provider failure. Preserve UNKNOWN for read and mutation boundaries.
9. **A7 history:** separate least-privilege read port, exact-scope historical-read authorization and attributable access history; immutable snapshot, bound cursors/pages, deterministic order, duplicate/gap/count/high-water/terminal checks and fail-closed UNKNOWN.
10. **A8 trust/failure domains:** threat model for Secret audit, D01 exception channel, Foundation audit, TIA application audit, identity, backup, witness/recovery/checkpoint authorities and privileged administrators. A separate table/service alone does not prove independence.
11. **D04 lifecycle:** classification, owner/steward/custodian, purpose and historical-read access, retention, legal/investigation hold, deletion/backup treatment, export/archive and jurisdiction remain unresolved; no values or permissions inferred.
12. **AD-040:** independent assurance remains required for evidence chain, source completeness, minimization, failure-domain independence and conformance evidence. Departmental reviews are bounded and do not substitute for it.

## 7. Explicit non-authorization and throughput guardrails

This mapping authorizes no schema/API/runtime change, durable audit or secret provider, stream/partition topology, permission, credential/key custody, retention/legal hold/deletion, historical-read grant, cross-source bridge, replay/restore, deployment, production alerting or production activation.

Secret confidentiality must not become a pretext for broad internal data silos or repeated approvals for routine permitted commercial work. The actual secret bytes remain tightly protected and never enter general collaboration or audit evidence; authorized internal collaboration on non-secret commercial facts remains governed by existing Group-wide sharing decisions. Apply exact controls to secret-material access, identity, provider administration and audit evidence, not ordinary research, comparison or coordination.

**Disposition:** EC-12 exact source mapping recorded. D02-W1-EC12-001 v1.1 remains a review-reconciliation draft; Architecture/Security status remains REVIEWED-WITH-BLOCKERS; D01 and D04 are ACCEPT-WITH-CONDITIONS only within their remits; AD-040 independent assurance remains outstanding. No runtime implementation or production use is approved. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
