# TIA Routed Provider Adapter Registry — Integration Increment

- **Status:** Draft integration; review and CI acceptance pending.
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

## Acceptance still required

1. Run focused TIA model runtime, provider-routing, and agent-execution tests on this branch.
2. Run the Enterprise acceptance suite and resolve its independent outbox health-probe failure.
3. Add adversarial adapter conformance coverage for timeout, cancellation, retries, malformed output, and provider identity mismatch.
4. Complete Issue #455's receipt-authenticity and production-control work before any paid route is enabled.
5. Complete code review and Owner approval; this PR is not production readiness.

No live provider, credentials, paid service, confidential-data transfer, or production activation is authorized by this increment.
