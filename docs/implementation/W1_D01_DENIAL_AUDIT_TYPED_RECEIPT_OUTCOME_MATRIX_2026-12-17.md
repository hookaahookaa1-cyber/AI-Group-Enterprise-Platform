# W1 D01 denial-audit typed receipt outcome matrix — test-only (17 December 2026)

**Baseline:** main after PR #1675, `d7cb840c4c9b0092472096b89dfdfdebd4218444`.  
**Status:** test-only characterization of the existing Foundation denial path; no runtime or operational-channel authorization.

## Source-grounded behavior

Current `ScopedAccessMixin._append_denial_audit` calls the shared typed `_append_authorization_audit` verifier. The verifier accepts only a matching `tia.foundation.audit-append.v1` receipt with exact event ID, content fingerprint, finite result code and a valid COMMITTED result. A COMMITTED `ACK_LOSS_CONFIRMED` is acceptable only because the repository adapter has positively read back the exact same event identity/content. UNKNOWN, STAGED, REJECTED, CONFLICT, invalid receipt and thrown append paths are unconfirmed for this denial helper.

Unlike the allowed path, the denial helper does not replace the original result with `AuditAppendNotConfirmedError`. It emits only the fixed payload-free diagnostic code and failure type, suppresses logging-handler errors, and preserves the original `AccessDeniedError` or `RecordNotFoundError`.

## Test-only addition

Added `tests/test_w1_denial_receipt_outcome_matrix.py` to characterize:
- UNKNOWN receipts for commit uncertainty, lookup unavailable and caller transaction active;
- STAGED, REJECTED and CONFLICT receipts;
- invalid content fingerprint and receipt schema;
- exact COMMITTED acknowledgement-loss confirmation;
- preservation of the primary denial and safe diagnostic behavior.

The test uses the in-memory repository and synthetic receipt objects. It does not simulate a real database commit, independently verify a physical failure domain, create a denial-gap record, or prove durable observability.

## Explicit non-claims and gates

- No change to production source, receipt semantics, authorization policy, schema, migration, permission, grant, identity, credential, provider, notification, deployment or storage topology.
- No durable denied-event recovery, quarantine, Operations create API, system principal, reconciliation worker, alerting or restart proof is implemented.
- The logical D01 contract remains accepted-with-conditions only; runtime remains NOT AUTHORIZED pending Owner topology and identity decisions plus remaining W1 evidence.
- D02 R8 remains OPEN; all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D01 durable denial visibility/recovery remains OPEN; W1/#521 remains OPEN / BLOCKING W2.

**Disposition:** safe test-only characterization of receipt outcome handling. It does not close D01 or W1.
