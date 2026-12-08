# W1 A9 — CI, Telemetry Dependency and Runtime Composition Boundary Follow-up

**Date:** 2026-12-08  
**Baseline:** current `main` at review time  
**Status:** BOUNDED SOURCE / WORKFLOW OBSERVATION — EXTERNAL SINKS AND HOSTED RETENTION UNKNOWN  
**Related:** `W1_A9_EXCEPTION_SINK_CONFORMANCE_MATRIX_2026-12-08.md`; `W1_A9_PROVIDER_ADAPTER_COMPOSITION_CENSUS_2026-12-08.md`; `W1_A9_D02_RECONCILIATION_FAILURE_DESCRIPTOR_PROPOSAL_2026-12-08.md`; FND-061.

## 1. Purpose

This follow-up advances A9's previously open CI/artifact and telemetry-configuration rows. It also rechecks the current TIA runtime composition boundary against exact source blobs. It is deliberately bounded: repository workflow files and dependency declarations cannot reveal organization-level GitHub retention settings, hosted runner internals, external log sinks, deployment environment variables, or dynamically installed instrumentation.

## 2. Exact source baseline

The following current-main file blobs were inspected:

| File | Blob SHA |
|---|---|
| `src/tia/agents/runtime.py` | `c72a6d1964cc388df44939d4d53a5ed2df501dbe` |
| `src/tia/agents/audit_sink.py` | `e9c66bb7acf0f890dd1426b55e566ae38d01b50e` |
| `src/tia/agents/tool_broker.py` | `0d20a6b58cc9facc01e9a8be3e4fd8a1f602d6d9` |
| `src/tia/provider_tool_adapters.py` | `2752099c2197fa7e6ca4d38b734e6fc91baa8da2` |
| `.github/workflows/tia-agent-tests.yml` | `545b0ca70ea1eb869b0dbba78d97db13b147c76e` |
| `.github/workflows/tia-tool-broker-tests.yml` | `d0afad52fa3fdcd7b1fd75340882ae85f7e28e84` |
| `.github/workflows/phase1-tests.yml` | `37e0b2acc6e7caa675294ca45330bba5ff4972c0` |
| `pyproject.toml` | `f1d86de42fdb3d9c5a797f82afd1cb523d2dd86d` |

## 3. Runtime and audit-sink composition recheck

### 3.1 Runtime factory

`build_tia_agent_runtime` requires caller-supplied:
- `foundation` and workload `credential_provider`;
- `executor` and `tool_registry`;
- `tool_adapters` mapping;
- `invocation_ledger`, `model_invocation_ledger`, and `audit_sink`.

It rejects a missing invocation ledger or audit sink and injects the caller's exact `tool_adapters` mapping and `audit_sink` into `ToolBroker`. It does not instantiate `FoundationRegistryToolAuditSink`, choose its repository, call `build_provider_tool_bindings`, launch a worker process, or activate tools. The runtime dataclass describes an explicitly composed reference runtime whose lifecycle remains caller-owned.

This confirms dependency-injection boundaries; it does not prove there is no external production composition root. No such root was identified by this bounded source review.

### 3.2 FoundationRegistryToolAuditSink

The inspected sink:
- accepts an injected Foundation `RegistryRepository` exposing `append_audit`;
- validates actor/task/correlation/tool/idempotency/digest/outcome fields and typed Foundation `Scope`;
- derives one opaque scope key using Business, else Company, else Group;
- creates a fresh `tia-audit:{uuid4()}` event ID per call;
- calls `append_audit` and returns no typed acknowledgement or event identity.

The sink does not itself establish same-event idempotency, exact-event read-back, or the selected repository's durability. The runtime builder does not prove the injected sink uses the same repository or transaction as the task and invocation stores.

### 3.3 Post-entry exception handoff

After the invocation ledger is marked `outcome_unknown`, ToolBroker dynamically checks the registered adapter for `record_reconciliation_case` and passes the original exception object as `error`. A hook failure and a later terminal audit failure are separately wrapped/chained. The only concrete hook implementation found in the bounded exact-identifier search remains `_ProviderUsageAdapter.record_reconciliation_case`; its type/reservation/receipt checks do not constrain future structural adapters. This remains a D02 interface decision, not a runtime change authorized by this note.

## 4. CI workflow and artifact observations

The following workflow files were inspected:

| Workflow | Scope | Artifact behavior visible in file |
|---|---|---|
| `tia-agent-tests.yml` | TIA agent/runtime and Foundation authorizer tests | No `upload-artifact` / `download-artifact` step found |
| `tia-tool-broker-tests.yml` | TIA ToolBroker and Foundation audit sink tests | No `upload-artifact` / `download-artifact` step found |
| `phase1-tests.yml` | Final Enterprise Batch Acceptance Tests, including D01–D09 suite | No `upload-artifact` / `download-artifact` step found |

A repository Actions-artifact listing query returned `total_count: 0` at the time of this review. This is a point-in-time observation for the repository-level artifact listing, not a proof about all past runs, expired artifacts, downloadable job logs, GitHub organization retention policy, runner caches, or externally copied artifacts.

The Project Activity Ledger workflow is a separate event ledger. It records bounded PR/issue/workflow metadata and first-line snippets for some comments. It is not an exception sink or a proof of sanitized runner logs. Its separate write path and retention/permissions must not be conflated with Foundation AuditEvent.

## 5. Telemetry dependency observations

`pyproject.toml` declares `opentelemetry-api>=1.44,<1.46` and includes a comment that FastAPI native telemetry currently uses the positional OpenTelemetry Logs API. The inspected dependency declaration does not itself declare an OpenTelemetry SDK, exporter, Sentry SDK, or crash-reporting package.

Bounded searches found no direct `sentry_sdk`, `capture_exception`, `record_exception`, `OTEL_EXPORTER`, or `logging.config.dictConfig` implementation in the searched repository index. These negative searches are not proof that framework auto-instrumentation, environment-driven configuration, hosted platform agents, transitive packages, or external collectors are absent.

No deployed environment, GitHub organization settings, secrets, variables, environment protection settings, runner image, hosted log sink, external telemetry account, or crash-reporting configuration was inspected.

## 6. Updated A9 disposition

| Surface | Current bounded evidence | Disposition |
|---|---|---|
| TIA runtime composition | Injected adapter map and audit sink; no production launcher identified in bounded source | SOURCE BOUNDARY CONFIRMED; EXTERNAL COMPOSITION UNKNOWN |
| Foundation tool audit sink | Fresh random event ID; untyped append; no same-event read-back | OPEN |
| Post-entry reconciliation hook | Original exception object crosses dynamic structural hook | OPEN / D02 DECISION REQUIRED |
| Three inspected test workflows | No artifact upload/download steps in these workflow files | BOUNDED NEGATIVE EVIDENCE ONLY |
| Repository Actions artifact listing | Zero artifacts returned at review time | POINT-IN-TIME ONLY |
| GitHub hosted job logs / retention | Not enumerated or read; organization settings not inspected | UNKNOWN |
| OpenTelemetry | API dependency declared; no SDK/exporter declaration found in inspected `pyproject.toml` | UNKNOWN AT RUNTIME |
| External tracing/logging/crash services | No deployment or host inspection | UNKNOWN |

## 7. Required closure evidence

1. Obtain authorized, read-only inventory of GitHub Actions organization/repository retention settings and relevant workflow-run log/artifact availability; do not alter retention.
2. Inspect the actual deployment composition root and runtime environment to identify adapter registration, selected Foundation repository, audit sink, invocation ledger, telemetry SDK/exporters and host-level instrumentation.
3. Define the accepted D02 minimized reconciliation-failure contract or remove the generic exception-object hook; include failure semantics for hook and terminal audit append exceptions.
4. Define typed `COMMITTED` / `REJECTED` / `UNKNOWN` append outcomes and exact same-event read-back separately from the exception DTO decision.
5. Exercise sentinel probes against every approved log, span, metric, incident, recovery, export, CI and external sink in the actual supported deployment harness.
6. Keep independent alert delivery, operator acknowledgement, retention and export authorization as separate controls; a local logger or CI workflow is not an independent operational exception channel.

## 8. Governance and non-authorization

Documentation/source/workflow review only. No application source, tests, schema, API, permission, provider, credential, key, telemetry configuration, retention, export, deployment, or production setting changed. No application tests were run. No new external sink or alert channel was selected or activated.

A9 remains OPEN / NOT PROVEN. D02 remains DRAFT / NOT ACCEPTED for the reconciliation descriptor. FND-061 remains PARTIAL / OPEN. D05, GAP-06, GAP-07 and A10 remain open. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
