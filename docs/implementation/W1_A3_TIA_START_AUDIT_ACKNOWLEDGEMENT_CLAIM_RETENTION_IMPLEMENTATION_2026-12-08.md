# W1 A3 — TIA Start-Audit Acknowledgement Claim-Retention Implementation Reconciliation

**Status:** BOUNDED NO-BLIND-REPLAY FIX IMPLEMENTED AND VALIDATED; EXACT AUDIT RESOLUTION / A3 ACCEPTANCE OPEN  
**Merged PR:** [#1088](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1088)  
**Merge commit:** adff471981140ba9cf9728fd597df839a3f1494c  
**Exact PR head:** a8c5553a42665f4fb44e3c5c2affb8db6633c5e5  
**Related:** ToolInvocationLedger; ToolAuditSink; A3 invocation identity/idempotency and UNKNOWN outcome review; D02 cross-class audit technical reconciliation draft

## 1. Source defect and corrected boundary

Before PR #1088, ToolBroker committed a ToolInvocationLedger claim in status started, attempted the started audit append, and called release_unstarted if the sink raised. The ToolAuditSink protocol returns no typed append receipt. The exception therefore could mean either:
- the append was definitively rejected before commit; or
- the append committed but the acknowledgement was lost.

Deleting the invocation claim in both cases made the same idempotency identity reusable. In the second case, a retry could create another start event and invoke the adapter again even though the first start event may already exist.

## 2. Bounded implementation

PR #1088 removes release_unstarted from the ToolBroker start-audit exception path.

When record_attempt(outcome="started") raises:
- ToolBroker returns a safe ToolBrokerError stating that the start-audit acknowledgement is unresolved and the invocation claim is retained.
- The existing ToolInvocationLedger row remains in status started.
- The adapter and Secret gateway are not entered.
- A same-identity retry reaches the existing claim and raises ToolReconciliationRequired before another start event or adapter invocation.
- No second effect journal or new schema/status is added.

The retained started state means the start boundary is unresolved and non-replayable. It does not assert that the provider was invoked.

## 3. Regression tests

Updated tests/test_tia_tool_broker.py:
- test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay uses FakeAudit, which appends the started event and then raises. It asserts one stored started event, a retained ledger row, no adapter call and blocked same-key retry.
- test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract makes the sink raise before appending. Because the sink interface does not provide a typed definite-rejection acknowledgement, the claim is still retained and same-key retry remains blocked.

Updated tests/test_tia_ec12_broker_gateway_integration_probes.py:
- the start-audit failure probe now expects ToolBrokerError and retained started ledger state;
- it retries the same identity and verifies ToolReconciliationRequired, with no Secret gateway or adapter entry.

**Review correction:** the earlier A3 draft's statement that the existing FakeAudit test did not simulate append-then-lost-ack was inaccurate. FakeAudit appends the event before raising. The defect in the old test was that it then expected the claim to be released and a retry to execute; the updated test now asserts the unsafe replay is blocked.

## 4. Exact-head CI

All workflows below ran on the exact PR head:
- TIA Governed Tool Broker: [48068063375](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063375) — SUCCESS.
- TIA Agent Runtime: [48068063460](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063460) — SUCCESS.
- TIA Reconciliation: [48068063298](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063298) — SUCCESS.
- TIA Governed Provider Integration: [48068063288](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063288) — SUCCESS.
- Final Enterprise Batch: [48068063340](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063340) — **SUCCESS; 1,007 tests, 0 failures, 0 errors, 0 skipped**.
- Project Activity Ledger: [48068063396](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48068063396) — SUCCESS.

No separate Audit Witness workflow result is claimed.

## 5. Remaining A3 gaps

This fix does not establish:
- typed Foundation append acknowledgement distinguishing COMMITTED, REJECTED and UNKNOWN;
- stable event identity returned to ToolBroker or exact same-event read-back after an uncertain append;
- automated reconciliation or safe release of a retained started claim;
- a durable operational exception channel for unresolved start-audit delivery;
- stable operation-key lifecycle across task, worker and attempt retries, including protection against callers inventing a new key;
- provider-side idempotency, provider operation identity/receipt/status lookup, or destination-side fencing for every provider;
- production ledger durability, backup/restore or restart conformance.

The existing ToolInvocationLedger remains the sole TIA effect record. Foundation audit events, provider-native receipts and the local invocation ledger remain distinct evidence sources. Do not create a parallel journal or infer remote provider deduplication from the local key.

## 6. Scope and phase status

No new provider, API, schema, permission, credential, key, external action, deployment or production wiring was introduced. The retained started claim intentionally blocks same-key replay pending reconciliation.

A3 is advanced only for safe claim retention at the start-audit acknowledgement boundary. A3, D02 cross-class technical acceptance, GAP-06/GAP-07 and W1/#521 remain OPEN / NOT ACCEPTED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
