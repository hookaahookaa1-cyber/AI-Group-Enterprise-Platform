# W1 D01 denial-gap test-only contract choreography — 17 December 2026

**Baseline:** main after PR #1672, `f4e14edd99dd623379e9f0a99be73fbe36a90a68`.  
**Status:** test-only logical-contract characterization; no runtime implementation or activation.

## Accepted logical contract exercised

The test fake is grounded in D01-W1-EC02-005, D02-W1-EC02-006, D04-W1-EC02-004, D05-W1-EC02-002 and ARCHSEC-W1-EC02-006:

- Original source event ID is the idempotency key; the immutable conflict tuple is source ID, D02 fingerprint, source family, exact scope tuple and failure code.
- Exact replay returns the same logical record; same source ID with changed fingerprint, source family, scope or failure code is CONFLICT and cannot overwrite.
- Source families are closed to `FND_003_011` and `FND_028_029`; failure codes are closed to the six D04 values.
- GROUP, COMPANY and BUSINESS require their exact tuple shapes. `SYSTEM_UNRESOLVED_TARGET` is limited to FND-003 family, never contains a Business ID, and may carry Group/Company references only when explicitly marked as derived from the trusted original context in this test input.
- The logical record contains only D04's minimized fields; raw actor, permission, exception and payload fields are excluded.
- A fake/in-memory result cannot claim durability. The test receipt is always `UNVERIFIED_FAILURE_DOMAIN`, carries a test-only failure-domain marker, and has no durability attestation.

## Test-only implementation boundary

Added `tests/test_w1_denial_gap_contract.py` with a self-contained `TestOnlyDenialGapRegistry`. It does not import production Foundation or Operations services, does not implement a credential/system principal, does not persist to any store, and is not reachable from `src/`.

The 10 tests cover exact replay, fingerprint conflict, scope/failure conflict, valid scope tuples, unresolved-target provenance, invalid scope tuples, closed vocabularies/fingerprint/UTC validation, minimized record fields, non-durable fake receipts, and FND-003's no-Business rule.

## Explicitly not established

This fake does not prove a trusted Operations create/read-back API, authenticated system identity, a real independent physical failure domain, durability/backup/restore, typed production receipt, read-only source-event reconciliation, retention/deletion/legal-hold/export, D02 R8 injected caller bindings, the 11 D05 row-level source/composition proofs, or W1 acceptance.

No production source, schema, migration, permission catalogue/grant, identity, credential, provider, notification, cloud resource or deployment changed. The original scoped authorization behavior remains unchanged: denial is preserved, while durable denied-event visibility remains open.

**Disposition:** safe test-only contract choreography under the existing logical decisions. Runtime remains NOT AUTHORIZED pending Owner topology/identity decisions and remaining W1 evidence. W1/#521 remains OPEN / BLOCKING W2.
