# AI Group Owner Dashboard

This React/TypeScript interface provides read-only model catalogue and archived synthetic evaluation views, plus Foundation-session-scoped TIA request intake and discovery-candidate review.

## Local development

- Install dependencies with `npm install`.
- Start the Vite development server with `npm run dev`.
- Build with `npm run build`; run unit tests with `npm test`.

The UI calls same-origin `/api/v1/ai/model-candidates` and `/api/v1/ai/model-evaluations` endpoints using the browser's existing session cookies. It also provides a read-only TIA research-coverage view backed by the authenticated `/api/v1/tia/requests/{request_id}/research-coverage` endpoint, and a TIA trade workspace for Business-scoped request listing/intake and discovery-candidate review. The TIA view requires a request ID and Business ID, preserves the exact-scope read boundary, displays UNKNOWN and blocking gaps without promoting them, and never selects sources or writes records. If the opt-in TIA application/API is not mounted, the UI shows an explicit unavailable state. The UI does not collect credentials or store tokens. The API must be mounted with the verified-Owner services and Foundation authentication. A 401/403/404 response is shown as an explicit unavailable state.

The model and research-coverage views are informational. The TIA trade workspace can create requests, record explicit accept/reject decisions, attach claim-level evidence, record counterparty verification checks, create RFQ drafts for internal Foundation approval, capture structured supplier offers, record explicit-input landed-cost scenarios and manual risk reviews, and generate persisted reports. It echoes the readable Foundation CSRF cookie on same-origin POSTs and leaves authorization and exact-scope enforcement to Foundation/TIA. Candidate acceptance promotes the candidate to a counterparty. The workspace does not initiate live research, contact suppliers, dispatch RFQs, accept offers, activate providers, authorize spend, or establish legal/compliance eligibility. RFQ approval handoff is not an RFQ dispatch. Offer capture requires an existing evidence reference but does not authenticate supplier origin; FX and cost inputs are manual assumptions, and incomplete scenarios remain incomplete rather than being ranked. TIA routes remain unavailable unless a trusted `TIAApplication` is mounted alongside the same `FoundationApplication`. No production hosting or deployment is configured by this package.

## Browser end-to-end tests

Playwright is the primary browser E2E tool for the Owner Dashboard.

- Run the browser suite with `npm run test:e2e`.
- Playwright configuration: `playwright.config.ts`.
- Dashboard browser specs and deterministic API fixtures: `e2e/owner-dashboard.spec.ts`.
- The suite covers the real React/Vite Dashboard UI in Chromium: overview rendering, catalogue navigation/filtering, refresh interaction, TIA research-coverage rendering and fail-closed D03 unavailability, plus Business-scoped TIA request/candidate review, evidence/verification recording, RFQ approval handoff, offer intake, explicit-input analysis, manual risk review, persisted reporting, and the missing-CSRF fail-closed path.
- The tests intercept the model-candidates, model-evaluations, and model-recommendations API requests with local fixtures. They do not contact Telegram, a live backend, or a real database.
- CI workflow: `.github/workflows/owner-dashboard-playwright.yml`; it runs Vitest unit tests, the TypeScript/Vite build, and Playwright E2E suite.
- The current Playwright webServer starts Vite's development server. Build validation is a separate CI step; the suite does not yet smoke-test the built production bundle.

Keep the existing Vitest `npm test` suite for unit/component-level tests. Use Playwright for browser behavior and UI regressions. Add separate, explicitly scoped integration tests before claiming Telegram → Backend → Database → Dashboard coverage. Never use fixture-based UI success as evidence of live service, persistence, authentication, notification delivery, or production acceptance.
