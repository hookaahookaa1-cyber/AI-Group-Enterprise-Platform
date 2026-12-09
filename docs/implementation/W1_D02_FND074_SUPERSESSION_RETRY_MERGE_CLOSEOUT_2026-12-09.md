# W1 D02 FND-074 — Supersession Retry Merge Closeout — 2026-12-09

**Decision:** D02-W1-FND074-002  
**PR:** https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1244  
**Merge commit:** `8e35b1b523b963166c5a011e0c1d7610d1615228`  
**Final tested PR head:** `e2a40706acf28d5019d39ca01c298f4c7dbde739`

## 1. Delivered

For Company Factory provisioning, a prior committed record for the exact intent key `(blueprint_id, blueprint_version)` is resolved before current latest-version/DRAFT eligibility checks when the `approval_request_id` matches. A different approval ID conflicts. A never-provisioned superseded version remains ineligible. New provisioning re-reads the exact Blueprint snapshot and rechecks latest-version/DRAFT eligibility inside the same transaction before writes.

This is a read-only idempotent resolution of a previously committed intent; it does not create another Company, Business, provisioning record or audit event. The existing return type and stable intent key are unchanged.

## 2. Verification

- Final Enterprise Batch run [#48385576015](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48385576015): **1,017 passed, 0 failures, 0 errors, 0 skipped**.
- Project Activity Ledger run #48385576098: success.
- Lost-COMMIT-ack test creates a newer Blueprint version before retry; same approval resolves the original record/event, a different approval conflicts, and no duplicate registry/audit rows appear.
- Validation/transaction race test inserts a newer version after pre-transaction validation but before transaction entry; the in-transaction latest-version check rejects the old version before writes.
- Existing never-provisioned superseded-version rejection and fresh-composition retry tests remain.

## 3. Remaining FND-074 gates

This closes only retry-after-supersession and the validation/transaction race in the SQLite Company Factory reference adapter. It does not close FND-074 or FND-055. Remaining work includes generic typed append/commit acknowledgement, independent exact-event read-back/history completeness, actual OS process-kill/restart, independent witness durability, production adapter conformance and production composition.

The next D02 action is to prepare the generic append/commit acknowledgement contract for Architecture/Security and D01/D04 review. No generic runtime implementation should proceed until those cross-domain dispositions are accepted.

## 4. Coordination

The canonical Master Execution Plan path remains held by open Draft PR #1067. This closeout does not modify that path; reconcile the Master Plan version/baseline after #1067 is merged or closed. D05's separate next item remains the exhaustive AST/static producer census. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED. No production or TIA activation is authorized.
