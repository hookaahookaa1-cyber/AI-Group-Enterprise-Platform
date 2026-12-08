# W1 A9 — Exception Sink Conformance Matrix (Bounded Current-Main Review)

**Review date:** 2026-12-08  
**Source baseline:** `ea19cd56a77039056c505f3e6b2d5da399a4d6a1`  
**Status:** PARTIAL COMPONENT EVIDENCE / CROSS-SINK CONFORMANCE NOT PROVEN  
**Purpose:** Convert the current A9 source observations into a testable sink-by-sink matrix, distinguishing existing regression evidence from missing proof. This is a bounded code-search and source-inspection record, not a universal static-analysis or production telemetry attestation.

## 1. Scope and evidence method

Inspected:

- `src/tia/agents/tool_broker.py`
- `src/tia/agents/secret_gateway.py`
- `src/tia/provider_tool_adapters.py`
- `src/group_foundation/secrets.py`
- `src/group_foundation/scoped_access.py`
- `tests/test_secret_provider.py`
- `tests/test_scoped_access_control.py`
- `tests/test_tia_ec12_broker_gateway_integration_probes.py`

Repository searches covered `logger.exception(`, `logging.exception(`, `logger.error(`, `exc_info=`, `traceback.format_exc`, `format_exception(`, `capture_exception(`, `record_exception`, `sentry_sdk`, `opentelemetry`, `sys.excepthook`, `threading.excepthook`, `failure_code`, `failure_type`, `__context__`, `__cause__` and the exact `record_reconciliation_case` identifier. Search results are discovery aids only; they do not prove that unindexed, dynamically configured or external sinks are absent.

## 2. Confirmed local diagnostic sites

| Source site | Trigger | Current fields | Existing test evidence | Bounded conclusion |
|---|---|---|---|---|
| `group_foundation.secrets._record_denial` | Secret authorization denial audit append fails | Fixed message, fixed `failure_code=secret_denial_audit_append_failed`, exception type name | `tests/test_secret_provider.py` captures log and excludes secret ID, scope key and sentinel exception detail | Payload-minimized local log path; handler failure is swallowed. Not durable alert delivery. |
| `group_foundation.scoped_access._append_denial_audit` | Foundation scoped-denial audit append fails | Fixed message, fixed `failure_code=authorization_denial_audit_append_failed`, exception type name | `tests/test_scoped_access_control.py` captures log and excludes employee/group IDs and sentinel exception detail | Payload-minimized local log path; handler failure is swallowed. Not durable alert delivery. |
| `tia.agents.tool_broker` pre-provider ledger transition | Trusted `ToolAdapterNotStarted` denial cannot finalize invocation claim | Fixed message, fixed `failure_code=tia_pre_provider_denial_ledger_transition_failed`, exception type name | `test_pre_provider_ledger_transition_failure_logs_only_fixed_diagnostic_fields`; `test_pre_provider_denial_survives_diagnostic_logger_failure` | Captured logger record contains only fixed failure code/type; sentinel exception text is absent; denial is preserved and the started claim remains non-replayable even when logger emission fails. |
| `tia.agents.tool_broker` pre-provider terminal audit append | Terminal `not_executed_before_provider` audit append fails | Fixed message, fixed `failure_code=tia_pre_provider_denial_audit_append_failed`, exception type name | `test_pre_provider_terminal_audit_failure_logs_only_fixed_diagnostic_fields`; `test_pre_provider_denial_survives_diagnostic_logger_failure` | Captured logger record contains only fixed failure code/type; sentinel exception text is absent; denial is preserved and the invocation remains `not_executed_before_provider` even when logger emission fails. |

The three modules contain four concrete `_logger.error` call sites in the inspected current-main source. All four sites now have bounded sentinel/log-capture evidence: the two Foundation tests and the two ToolBroker tests listed above. The ToolBroker suite also proves that a diagnostic logger failure cannot replace the caller-visible denial or make the invocation replayable. No site above establishes durable exception recording, paging, alert receipt, operator acknowledgement or an independent failure domain.

### 2.1 ToolBroker logger regression tests — current-main correction (2026-12-08)

The current `tests/test_tia_tool_broker.py` contains:
- `test_pre_provider_ledger_transition_failure_logs_only_fixed_diagnostic_fields`;
- `test_pre_provider_terminal_audit_failure_logs_only_fixed_diagnostic_fields`;
- `test_pre_provider_denial_survives_diagnostic_logger_failure`.

The first test injects a sentinel exception from `mark_not_executed`, captures the `tia.agents.tool_broker` logger, checks the fixed `failure_code` and exception type, asserts the sentinel is absent from the record fields, and confirms the ledger claim remains `started` and the adapter was not called.

The second injects a sentinel terminal-audit append exception, captures the logger, checks the fixed `failure_code` and exception type, asserts the sentinel is absent from record fields, and confirms the ledger remains `not_executed_before_provider` and the adapter was not called.

The third makes the diagnostic logger itself raise in both failure modes. It confirms the original `ToolAdapterNotStarted` denial survives, the expected non-replayable ledger state remains, and the adapter is not called.

These tests close the previously stated local logger-capture gap for the two ToolBroker sites. They do not establish that a logger handler actually delivers records to an operator, nor do they sanitize chained exception objects, the post-provider reconciliation hook, tracing/exporters, CI logs, crash reporting or external sinks.

## 3. Exception propagation and object-retention boundaries

### 3.1 Secret gateway

The current `TIAFoundationSecretGateway` catches Foundation authorization and SecretAccess retrieval exceptions, exits each handler, and then raises a normalized `TIASecretAccessDenied`. The two integration probes assert:

- original Foundation/Secret sentinel text absent from formatted traceback;
- normalized exception `__context__ is None`;
- normalized exception `__cause__ is None`;
- invocation ledger remains `not_executed_before_provider`;
- provider adapter was not entered.

This is narrow positive evidence for these two gateway branches only. It does not cover post-provider-entry exceptions, all wrappers or all instrumentation.

### 3.2 ToolBroker after provider entry

Once an adapter may have been entered, ToolBroker marks the invocation `outcome_unknown`, then passes the original `invocation_error` object to an optional dynamically discovered `record_reconciliation_case` hook. If the hook fails, ToolBroker raises a normalized `ToolBrokerError` chained from the reconciliation exception. If the subsequent outcome-unknown audit append fails, it raises a `ToolBrokerError` chained from the audit exception. When both succeed, it re-raises the original invocation exception.

The only concrete hook implementation found by exact-identifier search is `_ProviderUsageAdapter.record_reconciliation_case`. Its inspected implementation filters typed provider failure forms and persists typed reservation/provider/tool fields; it does not need to persist the raw exception message. The generic structural hook remains unconstrained: it can inspect `str(error)`, `repr(error)`, `error.args`, `__context__`, `__cause__` or traceback data. No conformance contract forces future or dynamically registered adapters to follow the one inspected implementation.

### 3.3 Chained exception surfaces

The inspected ToolBroker also has chained exceptions for capability-authorizer failure, denial-audit failure, invocation-ledger failure, stale-lease terminal-audit failure and post-entry reconciliation/audit failure. The secret gateway fix does not sanitize those independent paths. This is not proof that a sink leaks sensitive data; it is a reason not to treat gateway traceback tests as universal A9 closure.

## 4. Sink-by-sink conformance status

| Sink family | Current evidence | A9 status |
|---|---|---|
| Local Python logger diagnostics | Four bounded sites above; two Foundation sites have sentinel tests; two ToolBroker sites lack equivalent identified tests | PARTIAL |
| Standard formatted gateway traceback | Two gateway sentinel probes; context and cause both asserted absent | PROVEN ONLY FOR TWO GATEWAY BRANCHES |
| Raw exception object passed to reconciliation hook | One dynamic ToolBroker call passes raw exception; one typed concrete implementation found | OPEN / CONTRACT NOT PROVEN |
| Other exception wrappers/chaining | Several ToolBroker chained paths; no universal sanitized exception DTO | OPEN |
| Tracing / span exception capture | No matching explicit `record_exception` / `span.record_exception` source result in bounded search; dependency includes OpenTelemetry API | UNKNOWN; runtime/framework instrumentation not inspected |
| Metrics / telemetry exporters | No complete exporter/configuration inventory performed | UNKNOWN |
| Incident / notification records | Existing EC-12 docs characterize trusted creation and cross-source exception contract as not established | NOT PROVEN |
| Crash reporting / process hooks | No matching Sentry or process-excepthook source result in bounded search | UNKNOWN; external runtime configuration not inspected |
| CI / test artifacts and logs | Existing tests assert selected sentinels locally; no exhaustive workflow log/artifact export review | NOT PROVEN |
| Recovery / reconciliation / export | Source families and retention/export policy remain separate W1 gaps; no universal exception-field allowlist established | NOT PROVEN |
| Production logging/telemetry configuration | No deployed environment configuration or delivery evidence reviewed | NOT PROVEN |

A missing code-search match is not a positive assurance result. In particular, framework auto-instrumentation, deployment configuration, hosted log pipelines, test runner output, external crash services and platform-level telemetry may exist outside the inspected repository code.

## 5. Conformance cases to add after D02 contract disposition

These are proposed tests, not tests implemented or passed by this documentation change.

| ID | Proposed probe | Required assertion |
|---|---|---|
| A9-EX-01 | Inject sentinel in Foundation denial append failure; capture local logger | Sentinel, actor, scope and secret alias/value absent; denial remains denial |
| A9-EX-02 | Inject sentinel in scoped-access denial append failure; capture local logger | Sentinel and protected identifiers absent; denial remains denial |
| A9-EX-03 | Fail ToolBroker pre-provider ledger transition and capture logger | Only fixed failure code/type emitted; original normalized denial preserved; claim remains non-replayable |
| A9-EX-04 | Fail ToolBroker pre-provider terminal audit append and capture logger | Only fixed failure code/type emitted; original normalized denial preserved; audit gap explicit |
| A9-EX-05 | Provider exception with sentinels in message, args, context and cause; exercise reconciliation hook | Hook receives only an approved minimized typed DTO; raw exception object and traceback are not passed |
| A9-EX-06 | Substitute a hostile test adapter implementing the optional hook | Runtime contract rejects raw exception inspection/persistence; no message/args/context/cause/traceback in reconciliation records or logs |
| A9-EX-07 | Force hook failure and outcome-unknown audit failure independently and together | Invocation remains UNKNOWN/non-replayable; normalized public error contains no raw sentinel; failure states remain distinguishable |
| A9-EX-08 | Enable the actual supported tracing/logging configuration in a controlled test harness | Sentinel absent from captured logs, spans, events, metrics labels, exporter payloads and error reports |
| A9-EX-09 | Exercise incident, notification, recovery, export and CI/test artifact boundaries once their contracts exist | Field allowlists hold across every durable and exported representation; no raw exception or secret-bearing payload |
| A9-EX-10 | Make every local logging handler fail while primary denial occurs | Logging failure cannot replace denial, enable access, release invocation claim or create a false alert-delivered state |

The exact DTO shape, field allowlist and exception/incident contract must be specified and accepted through D02/D01/D04 and Architecture/Security review before implementing A9-EX-05 through A9-EX-10. Do not make a speculative runtime change to the generic hook merely to satisfy a test invented outside the accepted contract.

## 6. Decision and next work

1. Keep the two Foundation logger tests as bounded positive evidence; add targeted ToolBroker logger capture tests only after confirming the intended fixed-field diagnostic contract.
2. Close the generic hook boundary in D02 with a typed minimized failure representation, or explicitly remove the extension point from the accepted design. Do not pass arbitrary exception objects across a plugin/adapter boundary.
3. Inventory actual runtime tracing/logging/exporter configuration and workflow artifact retention before making any universal redaction claim.
4. Keep incident/notification, recovery, export and provider-native receipts separate from Foundation AuditEvent and SecretAccessAuditEvent.
5. Reconcile all A9 cases with the D02 versioned source/operation/acknowledgement contract; no runtime implementation before the required contract and independent review gates.

## 7. Governance and validation

Documentation/source review only. No runtime, test, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior changed. No application tests were run. No telemetry provider, exporter, crash reporter, alert channel, incident API, permission or retention policy is selected or activated.

A9 remains OPEN / NOT PROVEN. D02 remains REVIEWED-WITH-BLOCKERS. D05, GAP-06, GAP-07 and A10 remain open. W1/#521 remains OPEN / BLOCKING W2. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted; TIA production integration remains gated until accepted W7 and applicable Owner approvals.
