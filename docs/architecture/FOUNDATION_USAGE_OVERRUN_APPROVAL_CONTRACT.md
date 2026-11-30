# Foundation Provider Usage-Overrun Approval Contract

- **Status:** Proposed implementation contract
- **Related issue:** #448
- **Scope:** Foundation approval workflow extension for TIA provider-usage overruns
- **Non-goal:** Selecting providers, authorizing routine paid usage, or activating production services

## 1. Design rule

A usage overrun is a financial exception, not a generic paid-usage permission. Its approval must be an exact, bounded, time-limited decision made by the configured Owner through the existing Foundation approval-request lifecycle. TIA consumes the decision; it does not create or interpret a parallel approval authority.

The existing Foundation controls remain mandatory:
- active Owner-reserved permission and active `OWNER_ONLY` authority rule for the exact Business scope;
- registered requester and preparer;
- independent reviewer distinct from requester, preparer and Owner;
- final decision by the configured Owner;
- transactional audit of every state transition.

## 2. Immutable overrun binding

The typed approval artifact must bind the following immutable identity before the request can be submitted:

| Field | Requirement |
|---|---|
| approval_artifact_id | Unique Foundation-generated identifier |
| approval_request_id | Exact existing Foundation approval request |
| group_id / company_id / business_id | Exact hierarchy; validate Business belongs to Company and Group |
| case_id | Exact TIA overrun reconciliation case |
| reservation_id | Exact original usage reservation |
| task_id / executor_role_id | Exact execution identity |
| provider_id / provider_contract_version | Exact registered provider contract |
| service_id / tool_id / tool_contract_version and tool_contract_ref | Exact service and governed tool |
| idempotency_key | Exact provider invocation identity |
| payload_digest / receipt_digest | SHA-256 digests only; never raw payload or credentials |
| reserved_units / reserved_cost / currency | Original approved reservation ceiling |
| actual_units / actual_cost / currency | Typed provider receipt values |
| approved_max_units / approved_max_cost / currency | Explicit Owner-approved maximum, not inferred from actuals |
| created_at / expires_at | UTC timestamps with strict parsing |

All identifiers must be non-empty, bounded strings. Unit values must be positive integers (booleans rejected). Monetary values must be finite, non-negative decimal strings with a fixed currency code; binary floating point is not an acceptable storage representation. Currency must match the original reservation and receipt.

The artifact is immutable after creation. A changed provider, version, case, reservation, receipt, digest, amount, currency, or scope requires a new request and artifact. No task payload may supply policy IDs, approval IDs, maximums, or secret aliases.

## 3. Approval lifecycle

The typed artifact is linked to, and can only be finalized by, the existing Foundation request lifecycle:

`DRAFT -> SUBMITTED -> REVIEWED -> APPROVED`

Existing rejection and withdrawal paths remain. For the typed artifact, an approved decision is usable only while its explicit expiry is in the future and its revocation state is clear.

Add a post-approval revocation transition controlled by the Owner (or a future separately approved authority rule; none is implied here). Revocation requires a reason and an atomic audit event. Expiry is derived from the stored UTC deadline and cannot be extended in place. An expired or revoked approval is terminal for that artifact. A replacement requires a new request.

No reviewer, requester, preparer, TIA agent, provider adapter, or reconciliation worker may approve, extend, or revoke an Owner-reserved financial ceiling.

## 4. Verification contract

Immediately before coordinated settlement, the verifier must re-read the current Foundation repository state and require all of the following:

1. The linked request is `APPROVED`, and its action is the exact overrun action.
2. The active permission catalogue entry is Owner-reserved and the exact Business-scoped authority rule is active and `OWNER_ONLY`.
3. The final approver is the configured Owner; preparer, reviewer and approver are distinct; independent review is recorded as approved.
4. The artifact is neither expired nor revoked.
5. Every immutable identity field matches the live reconciliation case, invocation record, reservation and typed provider receipt.
6. Actual units and cost do not exceed the Owner-approved maximums; approved maximums do not exceed any separately configured policy ceiling.
7. Scope, currency, provider contract version, service, tool, idempotency key and digests match exactly.

A missing record, stale read, repository error, unsupported status, mismatch, or unverifiable field is a denial. Timeout, missing receipt, provider error, or ambiguous execution is never evidence of non-execution and never permits releasing a reservation.

The final verification must occur inside, or be protected by, the same coordinated transaction/CAS boundary that settles the invocation and usage reservation. A check performed earlier in the workflow is not sufficient.

## 5. Persistence and audit requirements

The SQLite reference adapter must persist the typed artifact and its lifecycle state with foreign-key or equivalent referential checks to the approval request and Business hierarchy. Reload must preserve exact decimal strings, UTC timestamps, immutable identity, expiry and revocation state.

Artifact creation, approval/revocation transitions and their payload-free audit events must be one repository transaction. Audit metadata may include IDs, scope, outcome, currency, amount ceilings and digests, but never raw request payloads, provider content, credentials or secret references.

Concurrent decisions/revocations must use compare-and-set semantics. Duplicate identical requests may be idempotent; conflicting mutations must fail closed. Audit failure rolls back the associated state transition.

## 6. TIA integration boundary

Foundation owns financial authority and the authoritative approval artifact. TIA owns the overrun case and settlement orchestration. TIA must call a Foundation verifier with trusted case/reservation/receipt identity; it must not pass a caller-supplied boolean such as `owner_approved=true`.

Settlement remains blocked until the verifier confirms the current artifact. Approval does not itself execute a provider call, create a new reservation, or authorize future usage beyond the exact case and approved ceiling.

## 7. Required tests

- valid owner-approved exact-case artifact passes;
- wrong Group/Company/Business, case, reservation, task, role, provider, contract version, service, tool, idempotency key, payload digest or receipt digest denies;
- wrong currency, fractional/boolean units, NaN/infinite/negative amounts, and over-ceiling settlement deny;
- pending, rejected, withdrawn, expired and revoked approvals deny;
- requester/preparer/reviewer/Owner role collision denies;
- reviewer cannot finalize; non-Owner cannot approve or revoke;
- immutable fields cannot be edited after submission or decision;
- new artifact is required for changed receipt or ceiling;
- duplicate and concurrent final decisions/revocations are safe and auditable;
- repository reload preserves all bindings and revocation/expiry state;
- injected audit failure rolls back the state transition;
- verifier re-reads state at settlement time and fails closed on repository errors.

## 8. Explicit non-authorization

This contract does not approve a specific overrun, provider, subscription, expenditure, credential, external data transfer, or production launch. SQLite tests are reference-adapter evidence only and do not establish production durability or immutable audit retention.
