# TIA Foundation Authorization and Transaction-Participant Contract

**Date:** 2026-12-11  
**Tracking:** #1358 (child work under the completed business-repository rollout #1329)  
**Status:** architecture contract and implementation sequence; no runtime cutover authorized

## 1. Decision

TIA Agent/Runtime PostgreSQL cutover remains **NO-GO** until Foundation identity, workload authentication, workforce/capability, approval, and audit dependencies have compatible PostgreSQL adapters and their transaction boundaries are proven by conformance and fault-injection tests.

A shared connection is necessary for a single PostgreSQL transaction, but it is not sufficient evidence that every Foundation operation participates in that transaction. The current Foundation workload-authentication flow contains an independently committed credential-replay operation followed by a separate session-plus-audit transaction. The contract must preserve those distinct boundaries unless a separately reviewed design changes them.

Do not claim cross-database atomicity. When a source and destination cannot share one transaction, use a durable source outbox, deterministic destination event identity, append-or-confirm/read-back, explicit source acknowledgement, and reconciliation of UNKNOWN outcomes.

## 2. Current source-backed behavior

### 2.1 Workload credential and session lifecycle

The current implementation is in:

- `src/group_foundation/trusted_identity.py`
- `src/group_foundation/application.py`
- `src/tia/agents/foundation_authorizer.py`

Observed sequence:

1. TIA obtains a fresh, short-lived workload credential just in time. Credentials are not placed in task envelopes, prompts, logs, or persisted task records.
2. `WorkloadIdentityBoundary` validates verified claims, issuer/audience, bounded lifetime and unique credential ID, then calls `WorkloadCredentialReplayStore.consume`.
3. The SQLite replay adapter requires an idle connection and owns an independent consume/commit boundary. It rejects consumption while a caller transaction is active. This is not part of the later session/audit transaction.
4. Foundation resolves the external identity binding and validates that the principal is an Active registered virtual agent with an active role assignment matching the requested Group/Company/Business scope.
5. Foundation creates the temporary identity session and appends the workload-authentication success audit event together inside `repository.transaction()`.
6. TIA checks each requested capability against Foundation permissions for the exact scope.
7. TIA revokes the temporary session. Foundation revocation and its audit event are committed together inside a Foundation repository transaction. Revocation failure denies execution.

Failure audit events for rejected workload credentials, principal validation and assignment validation are appended through Foundation's transaction-owning repository boundary.

**Implication:** the replay marker, session creation/success audit, permission reads and session revocation/audit are separate operation boundaries today. A future adapter must not silently flatten these into a single transaction or report them as one atomic unit.

### 2.2 Existing provider-neutral ports

Already implemented and merged:

- `FoundationWorkforcePort`: read-only worker identity, principal and exact-scope assignment facts. The repository adapter is SQLite/reference only.
- `FoundationWorkloadAuthorizationPort`: workload credential authentication, exact-scope permission checks and temporary-session revocation. It explicitly is not a transaction coordinator; its methods retain Foundation's existing operation ownership.
- `FoundationProviderUsageOverrunApprovalPort`: approval artifact lookup and live verification through a Foundation-owned boundary. Existing implementation remains tied to the reference repository transaction composition.
- `AgentCapabilityProfilePort`: capability-profile and capacity operations without binding TIA's resolver to a SQLite concrete repository.
- `AgentTaskStore`: provider-neutral task lifecycle contract. PostgreSQL adapter is now merged, but governed task envelopes and worker-directed claims are deliberately rejected until Foundation workforce/capability transaction participation exists.
- `PostgreSQLTIAToolInvocationLedger`: PostgreSQL tool-effect ledger; fenced claims require the task validator and invocation ledger to use the same exact psycopg connection.

The PostgreSQL Unit of Work composes only repositories exposing the exact same physical PostgreSQL connection. It does not bridge SQLite Foundation to PostgreSQL TIA, and does not create cross-database atomicity.

### 2.3 Audit event classes remain separate

Do not collapse these streams:

- Foundation authentication/session/authorization audit events.
- TIA task and attempt history.
- TIA tool invocation/effect lifecycle and its payload-free Foundation audit projection.
- Model invocation lifecycle.
- LOCAL/FREE model usage events and their source outbox.
- Provider usage events and their source outbox.
- Reconciliation/overrun decision events and their source outbox.
- Group Tool audit/witness events.

A successful append to Foundation `audit_events` does not prove that every TIA source event was witnessed, independently recoverable, or covered by the W1 audit architecture gates.

## 2.4 Current-main SQLite source census (2026-12-11)

A repository-scoped code search for `sqlite3 path:src/tia` returns **21 TIA Python files**. Cross-checks for `connection.execute`, `BEGIN IMMEDIATE`, `commit()`, `rollback()` and `executescript` identify the following concrete SQLite/reference surfaces. This is a source-backed inventory of direct SQLite-importing modules, not yet a claim that every indirect connection consumer across all 124 TIA Python files has been classified.

### Business repositories with PostgreSQL counterparts

| SQLite/reference module | PostgreSQL counterpart | Current status |
|---|---|---|
| `src/tia/analysis/repository.py` | `src/tia/analysis/postgres_repository.py` | Merged business repository adapter |
| `src/tia/offers/sqlite_repository.py` | `src/tia/offers/postgres_repository.py` | Merged |
| `src/tia/evidence/sqlite_repository.py` | `src/tia/evidence/postgres_repository.py` | Merged |
| `src/tia/outreach/sqlite_repository.py` | `src/tia/outreach/postgres_repository.py` | Merged |
| `src/tia/requests/sqlite_repository.py` | `src/tia/requests/postgres_repository.py` | Merged |
| `src/tia/companies/sqlite_repository.py` | `src/tia/companies/postgres_repository.py` | Merged |
| `src/tia/reporting/sqlite_repository.py` | `src/tia/reporting/postgres_repository.py` | Merged |
| `src/tia/discovery/sqlite_repository.py` | `src/tia/discovery/postgres_repository.py` | Merged |
| `src/tia/verification/sqlite_repository.py` | `src/tia/verification/postgres_repository.py` | Merged |
| `src/tia/analysis/operational_repository.py` | `src/tia/analysis/operational_postgres_repository.py` | Merged |
| `src/tia/research_integration/link_repository.py` | `src/tia/research_integration/postgres_link_repository.py` | Merged |

### Agent/runtime and cross-store stores

| SQLite/reference module | PostgreSQL counterpart | Boundary |
|---|---|---|
| `src/tia/agents/task_store.py` | `src/tia/agents/postgres_task_store.py` | Adapter exists; governed worker claims still reject until Foundation workforce/capability participation |
| `src/tia/agents/invocation_ledger.py` | `src/tia/agents/postgres_invocation_ledger.py` | Tool effect/idempotency ledger; exact-connection fencing contract |
| `src/tia/agents/model_invocation_ledger.py` | `src/tia/agents/postgres_model_invocation_ledger.py` | Model attempt lifecycle; separate from usage quota |
| `src/tia/agents/model_usage_governance.py` | `src/tia/agents/postgres_model_usage_governance.py` | Business-scoped LOCAL/FREE quota and source outbox |
| `src/tia/agents/model_usage_audit.py` | `src/tia/agents/postgres_model_usage_audit.py` | Foundation append-or-confirm relay; separate source ACK |
| `src/tia/agents/sqlite_reconciliation.py` | `src/tia/agents/postgres_reconciliation.py` | Same-connection case + tool invocation + provider usage + source audit outbox |
| `src/tia/agents/sqlite_usage_overrun.py` | `src/tia/agents/postgres_reconciliation.py` | Overrun case is supported; settlement requires exact-connection live Foundation approval revalidation |
| `src/tia/agents/runtime.py` | None | Explicit SQLite reference composition only; no PostgreSQL runtime composition/cutover |
| `src/tia/discovery/tool_adapter.py` | None | Governed candidate destination adapter remains SQLite-only; it fences task, invocation, request and candidate write on one SQLite connection |

### Remaining direct SQLite-only TIA modules

- `src/tia/analysis/risk_repository.py`: SQLite risk-review repository; no PostgreSQL counterpart found in current source search.
- `src/tia/discovery/tool_adapter.py`: candidate-write destination adapter remains SQLite-only as above.
- `src/tia/agents/runtime.py`: reference composition helper remains SQLite-specific and is not a production composition root.
- `src/tia/agents/foundation_workforce_port.py`: provider-neutral read port exists, but `RepositoryFoundationWorkforceAdapter` is still a SQLite/reference adapter; no PostgreSQL Foundation workforce adapter is present.

### Transaction and initialization findings

- `executescript` appears in `src/tia/agents/sqlite_reconciliation.py` and `src/tia/agents/sqlite_usage_overrun.py`; SQLite `executescript` can implicitly commit and these constructor initialization paths must not be nested in caller-owned transactions.
- Explicit `BEGIN IMMEDIATE` / commit / rollback ownership appears in the task store, tool invocation ledger, model invocation ledger, model usage guard, discovery candidate destination adapter, reconciliation store and overrun store. Their transaction boundaries are not interchangeable.
- The SQLite runtime factory requires exact connection identity between the task store, tool invocation ledger, model usage guard/model invocation ledger and (when governed workforce resolution is enabled) Foundation repository and capability profile repository.
- PostgreSQL adapters now exist for the business repositories and several Agent/Runtime stores, but there is still no PostgreSQL runtime composition proving Foundation identity/session/permission/audit, workforce, capability profiles, task claims and tool effects participate in the required transactions.
- This census does not close the direct-SQLite review: next source pass must classify indirect consumers, every constructor DDL path, each commit/rollback owner, the two remaining SQLite-only TIA repositories/adapters, and the complete Foundation/Group capability dependencies. Do not infer cutover readiness from adapter count.

## 3. Required transaction-participant contract

A future Foundation PostgreSQL implementation must expose explicit, testable participants rather than relying on object reachability or an assumed shared connection.

| Participant | Required responsibility | Transaction rule |
|---|---|---|
| Workload replay | Consume `(issuer, subject, credential_id)` once through expiry | Atomic uniqueness operation with explicit outcome; preserve its independent boundary unless redesigned and approved |
| Identity binding/session | Resolve active binding; create/read/revoke bounded sessions; preserve CSRF digest and session invariants | Session mutation plus its Foundation audit append must be atomic on the Foundation transaction owner |
| Workforce/assignment | Read employee, virtual-agent identity and exact active Group/Company/Business assignment | Read from the same snapshot used for a governed claim when claim atomicity is asserted |
| Capability profile/capacity | Validate allowed role/capabilities and reserve/release the exact worker slot | Capacity reservation and task lease claim must be one transaction |
| Authorization | Authenticate the trusted principal and check exact-scope permissions | Must preserve just-in-time credentials, replay protection, permission re-check and mandatory session revocation; disclose each operation's transaction owner |
| Approval verification | Re-read the exact active Owner-approved artifact and bind it to the settlement scope/action | Must join the settlement transaction when settlement correctness depends on live revalidation |
| Foundation audit | Append immutable, payload-minimized event records under Foundation authority | Must share the owning transaction for Foundation mutations; cross-store delivery requires append-or-confirm and source acknowledgement |

Every participant used in one PostgreSQL Unit of Work must expose the exact same psycopg connection identity. The UoW must reject mixed connections before the transaction begins. Repositories must not commit, roll back, or open independent transactions inside a caller-owned UoW.

The contract must also distinguish **transaction participation** from **operation sequencing**. The existing replay-consume boundary is independent and cannot be invoked while the SQLite caller transaction is active. A future PostgreSQL adapter must state whether it preserves this independent boundary or proposes a separately reviewed replacement.

## 4. Required Agent/Runtime transaction shapes

### 4.1 Governed task claim

The following state changes must be atomic on one PostgreSQL connection:

- Revalidate the immutable task policy and exact Group/Company/Business scope.
- Read current Foundation worker identity and active assignment.
- Read current Group capability profile and required capability evidence.
- Reserve the exact worker capacity slot.
- Claim the task, increment attempt and fencing generation, and append task-attempt history.

A failure at any point must leave no partial reservation or task claim. A stale worker, attempt or fencing generation must be rejected before any tool effect.

### 4.2 Tool effect claim

The task lease/fencing validation and unique tool invocation claim must remain atomic on one connection. Preserve the immutable idempotency key, exact task/tool/scope/payload-digest binding and UNKNOWN/reconciliation behavior. Never replay an effect merely because a caller or database acknowledgement was lost.

### 4.3 Foundation authentication and session

Authentication is a separate Foundation operation sequence under the current contract:

- Consume the one-time credential identifier.
- Resolve and validate the bound virtual identity and exact active assignment.
- Create the temporary session and append the success audit event atomically.
- Re-check the requested permission(s).
- Revoke the temporary session and append the revocation audit event atomically.

No task lease or tool effect is authorized merely because credential verification succeeded. Failure to authenticate, check permission or revoke the session must fail closed. If a commit acknowledgement is lost, the adapter must expose UNKNOWN and provide an exact read-back/reconciliation contract; it must not blindly repeat a one-time credential or create a second session/audit identity.

### 4.4 Independent stores and audit outboxes

Where TIA and Foundation cannot participate in one physical transaction:

1. Commit the source business/effect state and its source outbox row together.
2. Deliver with a deterministic destination event ID and a payload-minimized allowlist.
3. On uncertain destination append, read back by the same event ID and compare the complete immutable event.
4. Acknowledge the source outbox only after exact confirmation.
5. On uncertain source acknowledgement, read back the source row and reconcile PENDING/DELIVERED/UNKNOWN.
6. Preserve event-class ownership; do not route unrelated audit streams through a generic outbox.

## 5. Implementation sequence

1. **Complete the source census:** classify every direct SQLite consumer, constructor DDL path, runtime composition root and transaction owner. Identify every path that can commit or roll back independently.
2. **Foundation PostgreSQL adapter inventory:** map the required Foundation tables and existing schema contracts for identity bindings, sessions, workload replay, workforce/assignments, capability profiles, permission grants, approval records and audit events. No schema or permission expansion is implied by this document.
3. **Participant ports and adapters:** implement only the minimum provider-neutral interfaces and PostgreSQL adapters needed for the governed task-claim vertical slice. Keep SQLite as the reference adapter and run shared conformance against both.
4. **Exact-connection composition:** register Foundation workforce, capability profile, TIA task store and TIA tool invocation ledger in one PostgreSQL UoW. Reject mixed connections. Prove caller-owned transaction behavior and no repository-owned commit.
5. **Authentication boundary conformance:** test one-time replay consumption, session/audit atomicity, exact assignment and permission checks, revocation/audit atomicity, and failure/UNKNOWN reconciliation without weakening current behavior.
6. **Fault injection:** cover commit acknowledgement loss, rollback, concurrent claims, capacity contention, stale fencing, duplicate credential, duplicate audit delivery, conflicting read-back, source ACK loss and database unavailability.
7. **Cutover review:** only after PostgreSQL 17 conformance, TIA Agent Runtime tests, Enterprise Batch Acceptance and W1 Architecture/Security disposition. Runtime cutover remains separately gated.

## 6. Explicit non-goals and guardrails

- No runtime composition or PostgreSQL cutover in this change.
- No Supabase or production schema application.
- No new identity provider, credential issuer, secrets provider, paid service or external data transfer.
- No permission expansion, Group-scope bypass, cross-Company/Business reuse or weakened scope checks.
- No change to Owner approval authority or approval policy.
- No merging of D03 research masters into TIA.
- No claim that Foundation audit events are independently witnessed or that W1/#521 is closed.
- No live provider calls, external outreach, Telegram dispatch or production activation.

## 7. Acceptance evidence required before cutover

- Complete direct-SQLite and transaction-owner census accepted under #1358.
- PostgreSQL Foundation adapters with schema and repository conformance.
- Exact same-connection UoW tests for workforce + capability + task + tool invocation.
- Separate replay/session/audit transaction tests that preserve current semantics.
- Fault-injection proof for COMMITTED, ROLLED_BACK and UNKNOWN outcomes and exact reconciliation.
- All existing TIA and Enterprise acceptance workflows pass on the exact PR head.
- W1 GAP-06/GAP-07 and #521 remain open until their own Architecture/Security and operational acceptance criteria pass.

## 8. Source basis

- `src/group_foundation/trusted_identity.py`
- `src/group_foundation/application.py`
- `src/group_foundation/sqlite_repository.py`
- `src/tia/agents/foundation_authorizer.py`
- `src/tia/agents/foundation_workforce_port.py`
- `src/tia/agents/task_store.py`
- `src/tia/agents/postgres_task_store.py`
- `src/tia/agents/postgres_invocation_ledger.py`
- `src/ai_group_platform/unit_of_work.py`
- `docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md`
- `docs/implementation/TIA_PERSISTENCE_INVENTORY_AND_TRANSACTION_BOUNDARIES_2026-12-11.md`
- Issues #1358, #1329 and #521
