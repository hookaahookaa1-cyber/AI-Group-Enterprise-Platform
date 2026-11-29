# TIA Governed Agent Failover and Task Recovery

**Status:** Engineering design baseline approved by the Owner in conversation; implementation and production activation are not approved by this document.
**Scope:** Reference implementation for governed recovery of queued TIA agent tasks.
**Non-goals:** Provider selection, paid fallback, production dispatch, automatic permission grants, speculative parallel execution, or external commitments.

## 1. Decision

A logical task is bound to its immutable task contract and an approved execution policy, not permanently to one virtual employee. The policy may identify a primary worker and an ordered or policy-resolved pool of qualified alternates. A failover worker may execute only the same task contract, within the same Group/Company/Business scope and the same approved role, capability, tool, data, and effect constraints.

Eligibility is not authorization. Every attempt must independently authenticate its workload identity and revalidate the exact Foundation permissions required for that task. A substitute worker never inherits another worker's identity or grants.

## 2. Separate task, attempt, and ownership

- **Logical task:** Stable task ID, immutable input/output contract, scope, deadline, idempotency identity, and approved execution/effect policy.
- **Execution attempt:** Unique attempt ID, worker/virtual-employee identity, role, provider/model reference when configured, start/end times, failure classification, and result reference.
- **Lease ownership:** One authoritative current owner for a logical task at a time. Each ownership grant increments a monotonically increasing fencing generation. All heartbeat, completion, failure, and effect-journal writes must compare both the current owner and fencing generation atomically.

A random claim token may remain as an unguessable lease secret, but it is not a substitute for a monotonically increasing fencing generation. Expired or superseded attempts may not commit results even if their worker later returns.

## 3. Candidate eligibility

An alternate is eligible only when all checks pass:

1. It is in the task's approved worker/role candidate policy; a resolver may narrow, never widen, the task package's approved role allowlist.
2. Its virtual employee identity and active Foundation role are valid for the exact task scope.
3. It has current verified capabilities, competencies, tool access requirements, and available concurrency for the same task.
4. Its principal kind is permitted by the approved task policy.
5. Its workload credential is independently authenticated just in time.

No permission, capability, tool grant, scope, or role is added because failover occurred. Candidate selection and rejection reasons are auditable.

## 4. Failure classification and recovery

| Failure class | Recovery behavior |
|---|---|
| Worker/model/provider unavailable, transient transport failure, rate limit, bounded timeout | Retry according to bounded backoff; if policy permits, move to another eligible worker/provider |
| Lease expiry / worker process loss | Revoke prior ownership by advancing fencing generation; recover only after safe lease transition |
| Foundation authentication failure, missing/revoked permission, scope mismatch, policy denial | Fail closed; do not bypass by trying another worker |
| Invalid task/result contract or security violation | Dead-letter or require review; no automatic alternate execution |
| Output quality/acceptance failure | Send through the defined review/rework policy; do not misclassify as infrastructure failover |
| Unknown external side-effect outcome | Suspend automatic retry and reconcile the effect before any repeat |

Same-worker retry and alternate-worker failover are distinct policy decisions and are counted separately. All retries are bounded by task attempt limit and deadline. Backoff, circuit-breaker thresholds, and provider choices must be explicit configuration, not inferred defaults.

## 5. Side-effect safety

The reference runtime now composes a SQLite-backed `SQLiteToolEffectJournal` into the ToolBroker audit path. It records payload digests and operation identifiers (not payloads or secrets), tracks `STARTED`, `COMPLETED`, and `OUTCOME_UNKNOWN`, and blocks reuse of an existing task/tool/idempotency key. An uncertain operation can be reconciled only with an explicit actor reference and evidence reference; reconciliation records `RECONCILED_APPLIED` or `RECONCILED_NOT_APPLIED` and does not itself trigger another effect. An explicitly confirmed-not-applied operation still requires a fresh idempotency key for any later attempt.

Task/effect policy must distinguish read-only work, idempotent writes, and externally side-effecting or non-idempotent actions. Side-effecting operations require a stable idempotency key and durable effect journal/outbox or equivalent reconciliation evidence. If a worker disconnects after issuing an external operation and its outcome is unknown, the task enters a reconciliation-required state; the system must not blindly repeat the operation.

Tool authorization and approval remain separate from worker eligibility. The same task-level effect restrictions apply to every alternate.

## 6. Audit requirements

Append-only audit records must capture task and attempt IDs, prior/new owner, role and identity references, fencing generation, lease timestamps, failure class, retry-vs-failover decision, candidate evaluation outcomes, policy version/fingerprint, effect reconciliation state, and result acceptance. Secrets and raw credentials must never be persisted.

## 7. Required invariants and acceptance tests

- At most one authoritative active attempt per logical task.
- A stale fencing generation cannot renew, complete, fail, or append authoritative effects.
- An expired lease can be recovered atomically; concurrent claimers cannot create two current owners.
- A qualified alternate can continue the same immutable task contract and exact scope.
- An ineligible or out-of-allowlist alternate is rejected before execution.
- Missing/revoked Foundation permissions cannot be bypassed through failover.
- Retry and failover counters/policies are distinct and bounded.
- Unknown external effect outcomes block automatic replay until reconciled.
- Candidate selection, ownership changes, stale completion rejection, and recovery decisions are auditable.
- Existing task creation, assignment, tool approval, spend, and production launch boundaries remain unchanged.

## 8. Delivery sequence

1. **Domain contracts:** failure/effect classifications, immutable execution policy, attempt records, candidate decision records.
2. **Durable lease/fencing core:** schema migration, atomic generation advancement, compare-and-swap renew/complete/fail, attempt history.
3. **Identity-aware worker composition:** authenticated worker identity passed to execution authorization; approved candidate resolver; exact Foundation revalidation per attempt.
4. **Recovery orchestration:** distinguish retry, failover, terminal denial, review, and reconciliation-required outcomes.
5. **Effect journal and reconciliation:** implemented as a SQLite reference journal wired into the reference runtime; production-grade durable storage, immutable audit anchoring, and operator workflow remain open.
6. **Adversarial acceptance:** race tests, late worker return, worker/model outage, permission revocation, candidate escalation, uncertain side effect, restart/recovery.

Each increment is delivered behind tests and review. The SQLite adapter remains a reference/development adapter until production storage, monitoring, backup/restore, identity, grants, and operational acceptance are established.
