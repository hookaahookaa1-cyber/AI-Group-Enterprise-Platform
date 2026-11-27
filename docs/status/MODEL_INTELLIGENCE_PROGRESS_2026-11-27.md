# Model Intelligence Progress Report — 2026-11-27

## Executive status

The model-intelligence foundation has advanced from isolated services and a read-only dashboard to an explicit Owner composition factory merged into `main`. The platform is **not yet provider-connected or production-operational**. No model provider has been activated, no provider credentials or SDKs have been added, no paid API usage has been authorized, and no production deployment has occurred.

## Verified repository milestone

- PR #163, **TIA: compose Owner model intelligence services over trusted Foundation sessions**, was merged by squash.
- Merge commit: `cd6a876f1a6444bc1003b0aaefcb5a72aed77a02`.
- PR head: `0fdb84346d0bbacb6568a781ee3b16fdd24445b4`.
- The PR workflow run `46047274502` completed successfully; its unit-tests job and all listed steps succeeded.
- The merge commit is the current `main` SHA at report preparation time.
- No workflow runs were returned for the merge commit by the commit-workflow lookup. This report therefore does **not** claim post-merge CI success.

## What is now present

1. Provider-neutral workload routing/configuration foundations, versioned configuration, audit history and rollback.
2. Owner model-management APIs and read-only model catalogue, evaluation-history and recommendation APIs.
3. Synthetic evaluation harness and persisted evaluation history.
4. Advisory recommendation engine constrained to comparable dataset versions, with confidence and limitations.
5. Owner dashboard frontend for model catalogue, evaluation history and recommendations.
6. Owner model-intelligence composition factory that wires configuration, catalogue, evaluation and recommendation services into the FastAPI app.
7. Explicit Owner employee ID validation against the enrolled Owner principal and an active workforce identity.
8. Browser-session revalidation through Foundation using the secure session cookie.

## Important boundaries and caveats

- The composition factory is opt-in; its existence does not mean a production application has been composed, deployed or exposed.
- The session guard currently calls Foundation's `_trusted_employee_id` method. This is a private method and should be replaced with a supported public Foundation API when available.
- Owner identity validation currently expects Foundation's repository identities to be a dictionary and its repository connection to be the exact same SQLite connection object as the platform runtime. Confirm this against the production composition contract before wiring a deployed service.
- The dashboard is a source/build artifact, not a deployed production dashboard.
- Existing evaluation cases are synthetic. Their scores are not independent real-world truth.
- Recommendations are advisory only and do not change routes or activate providers.
- Catalogue entries must remain evidence-backed. Unknown prices, context windows, capabilities, limits, privacy and region fields must remain unknown rather than inferred.
- Free-tier classification restrictions remain in force; confidential business data must not be sent to unreviewed/free providers.
- No automatic fallback may incur paid spend without explicit Owner approval and metering.

## Remaining work

### P0 — verify the composed Owner application
- Add an integration test using real Foundation and PlatformRuntime objects, not only fakes.
- Confirm the shared SQLite connection contract and all runtime store attributes.
- Replace private Foundation method usage with a public trusted-session/identity API.
- Test cookie/session expiry, revocation, inactive identity, non-Owner access, CSRF on writes, and logout behavior through the composed FastAPI app.
- Run the full main-branch CI and retain its result.

### P1 — model research refresh (official-source only)
- Define a versioned source registry for official provider model/pricing/capability documentation.
- Record source URL, publisher/label, checked timestamp, retrieval timestamp, source revision/version where available, and freshness/expiry policy.
- Build a scheduled refresh workflow using the existing recurring scheduler and event/outbox contracts.
- The scheduler currently provides fixed-interval schedule storage and ticking; it does not itself provide a background process or cron service. A worker/runner must explicitly invoke ticks.
- Parse and normalize only verified official-source observations; preserve unknowns and provenance.
- Store candidate revisions append-only and publish freshness/staleness and source-change reports for Owner review.
- Do not add provider SDK calls, paid APIs, or unauthorised crawling as part of this phase.

### P2 — real provider adapter pilot (requires separate Owner approval)
- Select a limited provider/model pilot only after reviewing current official model identifiers, data policies, prices, and capabilities.
- Implement provider-neutral adapters, structured output validation, timeouts, retries, usage accounting and per-workload spend controls.
- Use synthetic or approved non-confidential test data first.
- No credentials, paid API calls, automatic fallback or provider activation until explicitly approved.

### P3 — operational dashboard and end-to-end verification
- Wire the frontend to the securely composed runtime.
- Add source provenance/freshness, spend/usage visibility, approval gates, routing history and operational health.
- Verify request-to-agent-to-provider-to-validated-output flows in a controlled environment before any production deployment.

## Recommended next implementation slice

Start with **P0 composition integration tests and the supported Foundation session API**, then implement the official-source model research registry and scheduled refresh worker. Keep provider activation and paid usage as separate approval gates.

## Status vocabulary

- **Merged:** code is present on the repository's main branch.
- **CI verified:** a specific workflow run completed successfully; only the stated run is covered.
- **Built:** source/build checks succeeded; this does not imply deployment.
- **Operational:** verified end-to-end in a running target environment.
- **Production:** explicitly deployed and monitored.

At report time, the composition factory is merged and its PR unit-test workflow succeeded. Provider integrations, scheduled model research refresh, production wiring and deployment remain incomplete.
