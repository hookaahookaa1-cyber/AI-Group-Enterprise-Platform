# TIA Routed Provider Adapter Registry — Integration Increment

- **Status:** Review candidate; focused TIA and Enterprise D01–D09 CI passed on the initial implementation commit. Additional adversarial tests are now being run on the latest branch head.
- **Decision:** DEC-ARCH-002.
- **Issues:** #417, #419, #455.
- **Activation:** No live provider, credential, paid usage, external data transfer, or production configuration is enabled.

## Implemented

- Immutable provider adapter registry keyed by provider ID and adapter contract version.
- Explicit supported model IDs and `structured_output` capability.
- Positive injected readiness check; missing, false, or failing readiness excludes the target.
- Route-to-runtime composition: changing the configured route selects the matching registered adapter without changing agent code or task contracts.
- Provider and model identity are checked against the selected target before output validation.
- Selected target, route position, adapter contract version, and adapter provider are recorded in task usage metadata.

## Deliberate paid-execution boundary

This integration excludes every `PAID` target. It does not call paid providers and does not attempt reservation or settlement. `ModelUsageReceipt` is typed adapter-reported data only; it is **not** a cryptographic authenticity proof and must not be treated as a trusted settlement source.

Paid execution remains blocked until Issue #455 supplies provider-specific signature/attestation verification bound to provider/version, service, request/receipt IDs, usage, cost, currency, idempotency, and request/response digests, together with Foundation approval, production persistence, audit, and recovery controls.

## Validation evidence

- Initial focused TIA workflow passed 17 tests on commit `71074f5`.
- Enterprise D01–D09 acceptance passed 698 tests on commit `71074f5`.
- Additional adversarial tests now cover model/provider identity mismatch, absent capabilities, throwing readiness checks with fallback, invalid adapter response types, and cancellation propagation. These tests require a fresh focused workflow run on the updated head.
- The earlier outbox health-probe failure was not reproduced in the recorded 698-test Enterprise acceptance run.

## Acceptance still required

1. Confirm the expanded focused TIA workflow passes on the latest PR head.
2. Re-run or confirm Enterprise acceptance against the latest PR head if required by branch protection.
3. Add a defined deadline/timeout policy and tests before claiming bounded provider execution; this increment does not add a timeout wrapper.
4. Complete Issue #455's receipt-authenticity and production-control work before any paid route is enabled.
5. Complete independent code review and Owner approval; this PR is not production readiness.

No live provider, credentials, paid service, confidential-data transfer, or production activation is authorized by this increment.
