# TIA Routed Provider Adapter Registry — Implementation Note

- **Status:** Reference implementation increment; review and test execution pending.
- **Decision:** DEC-ARCH-002.
- **Issue:** #417.
- **Provider activation:** None. No live provider, credential, paid usage, or production configuration is added.

## Implemented in this increment

### Versioned adapter registration

`ModelAdapterRegistration` binds a provider ID and adapter contract version to:
- one injected `ModelAdapter`;
- an explicit list of supported model IDs;
- an explicit capability list, currently requiring `structured_output`;
- an injected readiness check. Registration alone is not treated as proof that a provider is healthy or ready.

`ModelProviderAdapterRegistry` rejects duplicate provider/version keys, missing adapters, unsupported models, and adapters that do not declare the required capability. It is an immutable registry snapshot; configuration replacement creates a new validated snapshot with `with_registration`.

### Route-to-runtime composition

`RoutedLLMRoleExecutor`:
1. resolves the active role prompt and its data classification;
2. derives eligible targets from the configured route and registered adapter snapshot;
3. selects the configured primary/fallback through `ConfiguredModelRouter`;
4. resolves the exact provider + contract-version adapter;
5. binds the selected provider/model identity to the adapter call;
6. rejects a response whose provider or model identity differs from the selected target;
7. records target ID, route position, adapter provider ID and contract version in task usage metadata.

The task contract, role prompt, and business logic remain provider-neutral. Changing the route to another compatible and ready target changes which registered adapter receives the request. Adapters without a positive readiness signal are excluded; readiness-check errors fail closed.

### Paid-use safety boundary

This increment intentionally passes no paid approval to the router. Paid targets are not considered available by the routed executor. The existing raw boolean on the lower-level router remains for compatibility with existing callers/tests, but this new runtime composition does not accept or trust a caller-supplied approval boolean.

Paid provider execution remains blocked until a separate Foundation-backed per-attempt spend authorization and usage reservation/settlement boundary is implemented and tested.

## Tests added (not yet executed)

`tests/test_tia_model_provider_registry.py` covers:
- changing only the route selects a different registered fake adapter;
- missing/incompatible adapters fail before invocation;
- provider identity mismatch is rejected;
- paid targets are not implicitly selected.

The tests are committed as source but no focused TIA CI run or local test execution is claimed in this note. The existing D01-D09 enterprise workflow explicitly excludes TIA tests; its two runs for PR #418 failed on the same unrelated platform-probe test in tests/test_platform_probes.py. A dedicated TIA workflow is tracked in Issue #419.

## Remaining P0 work

1. Integrate the shared provider usage guard into this model execution path, including trusted metering and reconciliation for ambiguous outcomes.
2. The provider execution boundary now consumes a persistence-neutral ProviderUsageGuard port; the existing SQLite implementation remains the current adapter. Add a second adapter/contract suite before claiming production persistence-provider portability.
3. Bind a Foundation-backed per-attempt approval decision to the exact Business, provider, service, task and cost policy.
4. Add adapter conformance tests for cancellation, timeout, structured-output guarantees, usage receipts, retry/idempotency and data handling.
5. Run the focused and full acceptance suites, then adversarial review.

This increment is not production-ready and does not close Issue #417 or DEC-ARCH-002 acceptance.
