# W1 A9 — Current-Main Cross-Sink Redaction Reconciliation

**Status:** BOUNDED SOURCE REVIEW COMPLETE; CROSS-SINK REDACTION / METADATA POLICY OPEN / NOT PROVEN
**Inspected main:** 4cbf420feff7b3dc039caed2f7fe120bad980fa3 (2026-12-08)
**Related:** Issue #521; Master Execution Plan §§17.68–17.69; PRs #1102 and #1103; D02 EC-12 cross-class reconciliation

## 1. Purpose and scope

This note rechecks the A9 boundary after PR #1102 removed raw Foundation/Secret exception objects from the two normalized TIASecretAccessDenied paths. It distinguishes caller-facing exception normalization, local diagnostic logging, audit-stream records, and provider reconciliation handoff.

This is a bounded source/test review, not an exhaustive telemetry, deployment, sink, artifact, or runtime-environment inventory. No runtime or test code is changed by this note.

## 2. Confirmed current-main behavior

### 2.1 Secret gateway normalization

src/tia/agents/secret_gateway.py now leaves both exception handlers before raising the normalized TIASecretAccessDenied:
- Foundation authorization failure becomes the fixed message: Foundation denied secret retrieval.
- SecretAccessService failure becomes the fixed message: Secret retrieval was denied or unavailable.

The gateway does not log the caught exception or include the alias/reference in the normalized message. The current integration probes assert the raw Foundation/Secret sentinel text is absent from the formatted traceback and that the normalized exception has both __context__ is None and __cause__ is None. The provider adapter is not entered on these paths.

This is the narrow A9 fix evidenced by PR #1102 and its exact-head Enterprise Batch result (1,007 passed, 0 failures, 0 errors, 0 skipped). It is not a universal sanitizer.

### 2.2 Distinct evidence paths for pre-provider denial

- Gateway-local context, alias, capability, role and exact-Business checks raise TIASecretAccessDenied before SecretAccessService. They do not fabricate a SecretAccessAuditEvent.
- The ToolBroker has already written its own started attempt before entering the secret gateway. Its trusted ToolAdapterNotStarted handling records not_executed_before_provider and preserves the caller denial if ledger/audit bookkeeping fails.
- A Foundation authorization denial before SecretAccessService remains Foundation evidence; a SecretAccessService policy denial is recorded by the separate Secret audit source.
- Existing integration tests cover local alias denial, second Foundation denial, Secret policy denial, Secret denial-audit failure, and no provider adapter entry.

These source models and records remain distinct. A TIA Tool audit event is not a Secret event, and a Secret event is not a Foundation witness receipt.

### 2.3 Best-effort diagnostics

The inspected denial diagnostics in src/group_foundation/secrets.py, src/group_foundation/scoped_access.py, and src/tia/agents/tool_broker.py use fixed message text and bounded extra fields containing a fixed failure_code and exception type name. They do not interpolate exception text, secret bytes, alias, actor, or scope into the inspected diagnostic fields. A failing logging handler is swallowed so it cannot replace the primary denial.

These are best-effort local diagnostics only. They do not prove durable exception recording, alert delivery, operator acknowledgement, or an independent failure domain.

## 3. Remaining source-level exposure questions

### 3.1 ToolBroker exception chaining and adapter handoff

The current ToolBroker still uses exception chaining in several non-gateway paths, including capability-authorizer failure, audit-sink failure, and reconciliation-case creation failure. Formatted tracebacks for those paths may include the chained exception text.

After the invocation is marked outcome_unknown, ToolBroker passes the original invocation_error object to the trusted adapter hook record_reconciliation_case. The current _ProviderUsageAdapter.record_reconciliation_case implementation accepts only the typed ProviderOperationFailed / ProviderAccountingFailed cases, validates reservation identity and typed receipt fields, and does not stringify or persist the raw exception message in the inspected implementation.

However, the adapter hook boundary has no general sanitized-error DTO or source-wide contract prohibiting a different adapter implementation from inspecting/logging the raw exception object. This is an unresolved boundary, not proof that current code leaks secret material.

### 3.2 Metadata-bearing audit records

The separate SecretAccessAuditEvent contains principal, secret identifier, scope key, action, outcome, optional version identifier and timestamp. These are metadata references, not secret bytes. Their permitted use, sensitivity, retention and export treatment still require the D02/D04 metadata decision.

Foundation AuditEvent.reason remains a free-form string at the generic model boundary. The reviewed source does not establish a universal metadata allowlist or sanitizer for every producer and sink.

## 4. Not established by this review

No exhaustive evidence was established for:
- all provider adapters, wrapper exceptions, task/model execution errors or external framework handlers;
- tracing spans, metrics labels, telemetry exporters, crash reporting or centralized log processors;
- test-runner failure output, CI logs/artifacts, witness receipts, recovery pages/manifests/checkpoints, exports or reconciliation records;
- every success, denial, denied-append, provider-failure, UNKNOWN, read/list and exception-channel failure combination;
- production telemetry configuration or actual secret-provider behavior.

Search absence is not treated as proof that an external sink does not exist.

## 5. Required next work

1. Inventory every concrete record_reconciliation_case implementation and all exception-chaining/logging paths reachable from secret-aware ToolBroker calls.
2. Define a typed, payload-free error handoff for reconciliation hooks, including the exact allowed provider outcome/receipt metadata; do not pass arbitrary exception objects unless the approved contract explicitly permits it.
3. Complete D02/D04 decisions for SecretAccessAuditEvent identifiers, Foundation reason, correlation/scope metadata, retention and export.
4. Add exact-head sentinel tests across the approved concrete adapters and each configured log/trace/metric/export/test/CI sink. Tests must inspect both formatted tracebacks and structured metadata.
5. Keep UNKNOWN when a sink or failure domain cannot be inspected; do not claim a universal sanitizer or production redaction.

## 6. Disposition

- TIA secret-gateway raw exception-context removal: IMPLEMENTED / TESTED for the two inspected gateway wrappers.
- Fixed-field local denial diagnostics: IMPLEMENTED / TESTED on the inspected paths; best-effort only.
- ToolBroker reconciliation-hook raw exception-object handoff: CURRENT PROVIDER ADAPTER DOES NOT STRINGIFY IT; GENERAL HOOK CONTRACT NOT ESTABLISHED.
- Universal producer/sink redaction and metadata allowlist: OPEN / NOT PROVEN.
- A9: OPEN / NOT PROVEN.
- W1 / Issue #521: OPEN / BLOCKING W2.

No runtime code, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior is changed or authorized by this reconciliation. No application tests were run for this documentation-only increment.
