# Model Intelligence Progress Report — 2026-11-27

## Executive status

The model-intelligence foundation has advanced from isolated services and a read-only dashboard to an explicit Owner composition factory merged into `main`. The platform is **not yet provider-connected or production-operational**. No model provider has been activated, no provider credentials or SDKs have been added, no paid API usage has been authorized, and no production deployment has occurred.

## Verified repository milestone

- PR #163, **TIA: compose Owner model intelligence services over trusted Foundation sessions**, was merged by squash.
- Merge commit: `cd6a876f1a6444bc1003b0aaefcb5a72aed77a02`.
- PR head: `0fdb84346d0bbacb6568a781ee3b16fdd24445b4`.
- The PR workflow run `46047274502` completed successfully; its unit-tests job and all listed steps succeeded.
- PR #166, **use the public Foundation session API for Owner model routes**, was merged by squash.
- Merge commit: `f755975ccf1668c0962b3f052449575001aa12c5`.
- Its Phase 1 Foundation Tests workflow run `46051635217` completed successfully.
- PR #167, **official model research source registry**, was merged by squash at `538f84511f0cf03f0d30a3f6e9b4c17ed7d6e98c`.
- Its final-head Phase 1 Foundation Tests workflow run `46052029990` completed successfully.
- PR #168, **scheduled official model research source checks**, was merged by squash at `c7f2db01718ea94b256f5f9293a9f746e8234645`.
- Its Phase 1 Foundation Tests workflow run `46052262137` completed successfully.
- The current `main` SHA at report preparation time is `c7f2db01718ea94b256f5f9293a9f746e8234645`. No post-merge workflow runs were returned for these merge commits, so this report claims the stated PR CI results only.

## What is now present

1. Provider-neutral workload routing/configuration foundations, versioned configuration, audit history and rollback.
2. Owner model-management APIs and read-only model catalogue, evaluation-history and recommendation APIs.
3. Synthetic evaluation harness and persisted evaluation history.
4. Advisory recommendation engine constrained to comparable dataset versions, with confidence and limitations.
5. Owner dashboard frontend for model catalogue, evaluation history and recommendations.
6. Owner model-intelligence composition factory that wires configuration, catalogue, evaluation and recommendation services into the FastAPI app.
7. Explicit Owner employee ID validation against the enrolled Owner principal and an active workforce identity.
8. Browser-session revalidation through Foundation's public `resume_session` boundary using the secure session cookie; the Owner model guard no longer calls the private `_trusted_employee_id` method.
9. A real Foundation + SQLite integration test proving that an active Owner session is accepted and a revoked session is rejected.
10. A versioned official-source registry with append-only source definitions and observation history, including source publisher/URL, check and retrieval timestamps, HTTP outcome, ETag/Last-Modified, content hash, source revision, normalized facts, and freshness state.
11. Event-driven source-check scheduling helpers using the existing recurring scheduler, outbox, worker, and inbox. Observation writes join the inbox transaction so the observation and processed-event marker commit atomically.

## Important boundaries and caveats

- The composition factory is opt-in; its existence does not mean a production application has been composed, deployed or exposed.
- The session guard now uses public `resume_session`; the dedicated test verifies active-session acceptance and revocation rejection. Full composed-app integration coverage remains incomplete.
- Owner identity validation currently expects Foundation's repository identities to be a dictionary and its repository connection to be the exact same SQLite connection object as the platform runtime. Confirm this against the production composition contract before wiring a deployed service.
- The dashboard is a source/build artifact, not a deployed production dashboard.
- Existing evaluation cases are synthetic. Their scores are not independent real-world truth.
- Recommendations are advisory only and do not change routes or activate providers.
- Catalogue entries must remain evidence-backed. Unknown prices, context windows, capabilities, limits, privacy and region fields must remain unknown rather than inferred.
- Free-tier classification restrictions remain in force; confidential business data must not be sent to unreviewed/free providers.
- No automatic fallback may incur paid spend without explicit Owner approval and metering.

## Remaining work

### P0 — verify the composed Owner application
- Add an integration test using real Foundation, PlatformRuntime, and the composed FastAPI app together.
- Confirm the shared SQLite connection contract and all runtime store attributes.
- Test cookie/session expiry, revocation, inactive identity, non-Owner access, CSRF on writes, and logout behavior through the composed FastAPI app.
- Run the full main-branch CI and retain its result.

### P1 — complete model research operations (official-source only)
- The versioned source registry and scheduled source-check event/handler foundation are now merged.
- Add an explicitly supervised runner that invokes scheduler ticks and drains the event worker; no background process is started automatically by the scheduler.
- Seed the registry with a small, reviewed set of official provider model/pricing/policy/status sources and source-specific freshness rules.
- Implement injected, allowlisted official-source retrieval and parsers with bounded response size, timeouts, content-type checks, and provenance. No general-purpose crawling.
- Normalize verified observations into candidate catalogue revisions only through an auditable review/promotion step; source checks must not auto-approve models or alter routes.
- Publish freshness/staleness and material source-change reports for Owner review.
- No provider inference API calls, paid feeds, or unapproved crawling in this phase.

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

Continue with **P0 full Owner-composition integration tests**, then wire the source registry and scheduled handler into a supervised runner and add a minimal official-source allowlist. Keep provider activation, confidential-data eligibility, and paid usage as separate approval gates.

## Status vocabulary

- **Merged:** code is present on the repository's main branch.
- **CI verified:** a specific workflow run completed successfully; only the stated run is covered.
- **Built:** source/build checks succeeded; this does not imply deployment.
- **Operational:** verified end-to-end in a running target environment.
- **Production:** explicitly deployed and monitored.

At report time, the composition factory is merged and its PR unit-test workflow succeeded. Provider integrations, scheduled model research refresh, production wiring and deployment remain incomplete.
