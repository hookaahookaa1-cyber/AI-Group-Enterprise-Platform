# D02-W1-FND074-002 — Resolve Prior Company Provisioning Before Latest-Version Eligibility

**Decision date:** 2026-12-09  
**Department:** D02 Technology & AI Systems  
**Authority:** DEC-AUTH-001 as clarified by DEC-AUTH-002; D02 remit under DEC-W1-001  
**Status:** APPROVED — bounded Company Factory idempotency/retry rule  
**Related:** D02-W1-FND074-001; D05-W1-FND074-001; FND-074; Issue #521; PR #1242.

## 1. Decision

For Company Factory provisioning, a previously committed record for the exact intent key `(blueprint_id, blueprint_version)` takes precedence over current latest-version/DRAFT eligibility checks when resolving a retry.

If `get_for_blueprint(blueprint_id, blueprint_version)` returns a prior provisioning record:

1. The caller must still hold a valid Owner context.
2. If the supplied `approval_request_id` matches the approval recorded on that prior provisioning record, return the exact prior record unchanged.
3. Do this before the current-latest-version and DRAFT eligibility checks. A newer Blueprint version may now be latest; that does not invalidate resolution of an already committed prior intent.
4. Do not create another Company, Business, provisioning record or audit event. Do not re-run approval verification as if a new provisioning action were being requested.
5. If the supplied approval ID differs from the prior record's approval ID, raise `CompanyProvisioningConflict`; do not disclose or substitute another approval.

This is a read-only idempotent resolution of an already committed intent, not permission to provision an obsolete Blueprint version.

## 2. New provisioning remains gated

If no prior record exists for the exact intent key:

- The Blueprint must still be the latest version for its brief and scope.
- It must still be in DRAFT status and contain the required proposed names.
- The exact-scope Owner approval must still be active and bound to that Blueprint version.
- These conditions must be rechecked inside the same SQLite transaction before any Company, Business, provisioning or audit writes. Re-read the Blueprint snapshot and reject if it changed after initial validation.

A never-provisioned superseded version remains ineligible. A different approval ID for a previously provisioned intent remains a conflict.

## 3. Identity and evidence boundaries

- Preserve the existing stable intent key `(blueprint_id, blueprint_version)`; do not mint a new idempotency key.
- The prior record's `approval_request_id` is part of the replay-match condition.
- The Owner-context check remains mandatory before either replay resolution or new provisioning.
- The current `CompanyProvisioningRecord` return shape is unchanged. This decision does not claim to distinguish CREATED from REPLAYED in a typed result.
- The audit event from the original commit remains the single event for the intent; a retry must not append a second event.

## 4. Required conformance tests

- Simulate a successful COMMIT followed by lost acknowledgement.
- Before retry, create a newer Blueprint version for the same brief/scope.
- Retry the original `(blueprint_id, blueprint_version)` with the same approval ID and prove the original record is returned without new writes/events.
- Retry that prior intent with a different approval ID and prove `CompanyProvisioningConflict`.
- Inject a newer Blueprint version between pre-transaction validation and transaction entry; prove the in-transaction recheck rejects the old version before any registry/provisioning/audit write.
- Preserve the existing test that a never-provisioned superseded Blueprint version is rejected.
- Preserve same-version fresh-composition and normal approval/atomicity regressions.

## 5. Boundaries and remaining work

This decision applies only to the Company Factory SQLite development/reference adapter. It closes the specific retry-after-supersession edge in FND-074; it does not close FND-074 or FND-055.

It does not define the generic Foundation append/commit acknowledgement contract, independent exact-event read-back, actual OS process-kill/restart, independent witness durability, production adapter conformance, provider/credential/key selection, or any Owner-reserved commercial/legal/security decision. Those remain separately gated by the A10 append-contract decision requirements and applicable Architecture, Security, D01, D04 and D05 dispositions. No production activation is authorized.


## 6. Implementation outcome — 2026-12-09

Implemented by PR #1244, merged as `8e35b1b523b963166c5a011e0c1d7610d1615228`. Final PR head `e2a40706acf28d5019d39ca01c298f4c7dbde739` passed Final Enterprise Batch #48385576015 (1,017 passed, 0 failures, 0 errors, 0 skipped); Project Activity Ledger #48385576098 succeeded. The lost-COMMIT-ack-after-supersession test and the pre-validation/transaction supersession race test both pass. This confirms only the bounded SQLite reference-adapter behavior defined in this decision.
