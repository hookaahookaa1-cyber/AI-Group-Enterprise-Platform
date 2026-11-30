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

- Latest focused TIA workflow passed **30 tests** on commit `72d68ec`, including the required routing and runtime-composition modules.
- Latest Enterprise D01–D09 acceptance passed **698 tests** on the same commit.
- Adversarial registry tests cover model/provider identity mismatch, absent capabilities, throwing readiness checks with fallback, invalid adapter response types, and cancellation propagation.
- Runtime composition now requires explicit invocation-ledger and payload-free audit-sink dependencies, matching the ToolBroker's mandatory safety contract.
- The earlier outbox health-probe failure was not reproduced in the recorded 698-test Enterprise acceptance run.

## Acceptance still required

1. Complete independent code review and Owner approval; this PR is not production readiness.
2. Add a defined provider-adapter deadline/timeout policy and direct conformance tests. The outer AgentExecutionService currently enforces the task deadline, but the adapter interface itself does not define a provider-specific timeout/cancellation contract.
3. Complete Issue #455's receipt-authenticity and production-control work before any paid route is enabled.

No live provider, credentials, paid service, confidential-data transfer, or production activation is authorized by this increment.
