# AI Group Owner Dashboard

This is a read-only React/TypeScript interface for the model catalogue and archived synthetic evaluation reports.

## Local development

- Install dependencies with `npm install`.
- Start the Vite development server with `npm run dev`.
- Build with `npm run build`; run unit tests with `npm test`.

The UI calls same-origin `/api/v1/ai/model-candidates` and `/api/v1/ai/model-evaluations` endpoints using the browser's existing session cookies. It does not collect credentials or store tokens. The API must be mounted with the verified-Owner services and Foundation authentication. A 401/403/404 response is shown as an explicit unavailable state.

This view is informational only: it does not approve candidates, change routes, activate providers, or authorize spend. No production hosting or deployment is configured by this package.