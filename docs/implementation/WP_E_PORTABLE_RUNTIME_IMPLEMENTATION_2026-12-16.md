# WP-E — Portable runtime implementation slice (16 December 2026)

**Branch:** \`tia/wp-e-portable-runtime-20261216\`  
**Base:** \`fbb047cad88b2a37bfa6362f3564f873e5097004\`  
**Status:** PR #1587 merged; local/CI acceptance passed (not production acceptance)  
**Scope:** local/CI packaging and process lifecycle only; no deployed composition or cloud resource.

## 1. Governing decisions and ownership

- ADR-003 already selects Google Cloud Run as the initial runtime target. This work does not reopen or change that decision and does not select Railway.
- D02 owns technical runtime/API/worker composition and lifecycle engineering under the approved departmental mandate.
- D01 owns operational coordination, readiness, ownership coordination, runbooks and operational handoffs.
- Foundation remains authoritative for identity, exact-scope authorization, approvals and governed secret access.
- GCP project/account/region/billing, service accounts/IAM, live secret bindings, external credentials, cloud resource creation and deployment/cutover remain Owner-reserved.

The Owner's 16-Dec clarification on Issue #521 explicitly allows provider-neutral/local/CI packaging and lifecycle conformance work without activating external services.

## 2. Implemented files

| File | Purpose |
|---|---|
| \`Dockerfile\` | One Python 3.11 slim OCI image, installed from the project package, non-root UID 10001, port 8080 and liveness healthcheck. |
| \`.dockerignore\` | Excludes Git, test/dev artifacts and local environment files from the image build context. |
| \`src/ai_group_platform/runtime_entrypoints.py\` | Shared explicit \`module:callable\` factory loader and bounded environment parsing. |
| \`src/ai_group_platform/structured_logging.py\` | JSON stderr logging, bounded metadata and bearer/credential-field redaction; raw ASGI access logging disabled. |
| \`src/ai_group_api/runner.py\` | API process command; requires \`AI_GROUP_API_FACTORY\`, supports host/port and graceful shutdown settings. |
| \`src/tia/agents/worker_runner.py\` | Worker command; requires an explicit managed runtime factory, bounded batch/poll settings, SIGTERM/SIGINT batch-boundary drain and mandatory resource close. |
| \`pyproject.toml\` | Optional \`server\` extra with Uvicorn and \`ai-group-api\` / \`ai-group-tia-worker\` commands. |
| \`.github/workflows/tia-portable-runtime.yml\` | Focused lifecycle tests plus Docker image build in CI. |
| \`tests/test_portable_runtime.py\` | Explicit factory, environment bounds, redaction, graceful batch-boundary stop and resource-close tests. |

## 3. Safety and composition boundaries

This implementation deliberately does **not** default to \`ai_group_api.app:app\`. The module-level app is the health/OpenAPI-only default, not the TIA business API. The API command fails closed unless a trusted \`AI_GROUP_API_FACTORY=package.module:factory\` is supplied by the deployment/image composition.

The worker command likewise does not construct a database, Foundation application, identity, permission, audit sink, model provider or adapter. Its configured factory must return a managed object exposing:
- \`worker.run_once(limit=..., worker_id=...)\`;
- \`close()\` (sync or async), called in a \`finally\` path.

This is a process/lifecycle contract, not a production TIA worker composition. Current \`build_tia_agent_runtime\` remains a caller-owned SQLite reference builder; DB2-L / #1358 remains open. No production PostgreSQL task-store composition is introduced.

## 4. Runtime behavior

- API host defaults to \`0.0.0.0\`; port defaults to 8080 and honors explicit \`AI_GROUP_API_PORT\` before platform \`PORT\`.
- API graceful shutdown defaults to 8 seconds and is bounded to 1–9 seconds, leaving margin inside Cloud Run's documented 10-second SIGTERM-to-SIGKILL window. See https://docs.cloud.google.com/run/docs/container-contract.
- Worker batch size is bounded to 1–100; poll interval is bounded to 0.1–300 seconds.
- Worker identity is an explicit operational lease label (\`AI_GROUP_WORKER_ID\`), not an authentication credential or Foundation principal.
- SIGTERM/SIGINT sets a stop event. An in-flight \`run_once\` batch is allowed to complete; the loop does not start another batch and closes the managed runtime. A host hard-kill still relies on the underlying lease-expiry/recovery contract.
- JSON logs include only bounded metadata fields. Access URLs/query strings are not emitted by Uvicorn access logging. Application code remains responsible for not logging prompts, provider payloads, secrets or personal data.

## 5. Explicit non-claims

This PR does not:
- create a concrete API factory or TIA worker factory;
- prove the 38 Group OS \`require_scope\` bindings or any D05 EC-02 row;
- implement Cloud Run metadata-token acquisition, workload credential exchange, service-account registration, signing keys or Foundation workload issuance;
- add Postgres runtime persistence, durable distributed queue/lease, scheduler, quota coordinator or database migrations;
- configure GCP, Artifact Registry, Cloud Logging, Secret Manager, IAM, billing, networking or a Cloud Run service;
- transfer credentials/data, activate a provider, deploy, cut over or establish production readiness.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; TIA DB2-L/#1358 and production/#455 remain open.

## 6. Acceptance and next increment

Exact-head CI must pass:
1. \`tests/test_portable_runtime.py\`;
2. the \`TIA Portable Runtime\` workflow, including Docker build;
3. Final Enterprise Batch Acceptance;
4. Project Activity Ledger.

After this slice passes, the next safe WP-E work is to add a local synthetic API factory and managed worker harness only if it reuses existing reference services without implying production composition. Actual TIA service composition remains dependent on #521 and #1358. The production Cloud Run deployment is a separate Owner approval gate.


## Post-merge follow-up — Cloud Run shutdown budget

PR #1587 merged as `cdea11025d35bb75efb107d4356cb0900e1c3e30`. Follow-up PR #1588 merged as `51faca97709d394cda36cce463eda429c546dc7d`; Uvicorn graceful shutdown defaults to 8 seconds and is bounded to 1–9 seconds, leaving margin inside Cloud Run's documented 10-second SIGTERM grace period before SIGKILL. This does not change the scope or acceptance of the merged WP-E package.

This remains local/CI packaging only. No production factory, Cloud Run resource, IAM/secret binding, credential, billing, provider activation or deployment is included.


## Restart-stable TIA claim supervisor identity — 20 December 2026

The portable worker launcher now accepts optional `AI_GROUP_TIA_WORKER_SUPERVISOR_ID`. When supplied, it forwards this value to `TIAAgentTaskWorker.run_once(supervisor_id=...)`, which resolves a durable PostgreSQL claim-intent cursor before each one-task claim.

- The supervisor ID must be stable across process restarts and unique per logical worker supervisor.
- The worker identity remains separately supplied by `AI_GROUP_WORKER_ID`; a supervisor ID cannot be rebound to another worker.
- Durable supervisor-intent mode requires `AI_GROUP_WORKER_BATCH_SIZE=1`; larger batches fail closed and the managed runtime is closed.
- If the supervisor ID is absent, the portable runner retains legacy claim behavior. A PostgreSQL deployment using durable claim recovery must explicitly configure it.
- The launcher remains a lifecycle shell. It does not construct the PostgreSQL task store, apply migrations, configure Foundation identity or create a production runtime factory.
