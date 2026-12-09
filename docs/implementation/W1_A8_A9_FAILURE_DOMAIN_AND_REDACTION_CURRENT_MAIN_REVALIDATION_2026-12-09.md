# W1 A8 / A9 — Failure-Domain and Redaction Current-Main Revalidation

**Date:** 2026-12-09  
**Current-main baseline:** `d606518e8d79f450ba2edf2d50b5dbc108651e85`  
**Status:** Bounded source/workflow revalidation — A8 and A9 remain OPEN / NOT ACCEPTED  
**Authority:** Documentation only. No runtime, provider, key, credential, permission, retention, backup, restore, telemetry, export, deployment or production change authorized.

## 1. Purpose and correction discipline

This packet refreshes the recovered A8 threat/failure-domain and A9 minimization/redaction findings against current main after PRs #1213–#1215. It does not merge stale PR #1067 or assume that an interface, class, test, local database or separate workflow proves production independence.

## 2. Current-main source inventory

| Source | Current-main blob SHA | Revalidated boundary |
|---|---|---|
| `src/group_foundation/secrets.py` | `95530d21de77a9b40e9d72a4262631b78adc24a2` | Secret object repr redaction, metadata-only event shape, denial-preserving best-effort diagnostic and post-operation audit ordering. |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | Foundation audit repository Protocol and filtered listing boundary. |
| `src/group_foundation/sqlite_repository.py` | `2f162280d7d5aad8142144e84b4416258752330c` | SQLite reference persistence for Foundation audit and local transaction/read semantics. |
| `src/ai_group_platform/incidents.py` | `921bec7b94b28685a8214bb1c7b9d99edb81f959` | Local incident registry and health projection. |
| `src/ai_group_platform/internal_notifications.py` | `0de0f95ef98f796dbd9d5a9f4208fcc7915f3cfe` | SQLite internal inbox, local acknowledgement/resolution and caller-transaction participation. |
| `src/ai_group_platform/health.py` | `c4612f7139744b5059d07a995a579789705292a2` | In-process health/metric registries. |
| `src/ai_group_platform/runtime.py` | `8b327e0d629356e9e0ef052bd71d6a2479c0d03a` | Shared runtime composition and health/incident call boundaries. |
| `src/group_operating_systems/tools/audit.py` | `f1c4979277624d51b3f486b5ff0914009285616a` | Group Tool immutable local event/hash-chain/outbox model. |
| `src/group_operating_systems/tools/audit_witness.py` | `7a753cd0be1c9bff63be9b239bf675058e76fde9` | Append witness Protocol/coordinator and reference implementations. |
| `src/group_operating_systems/tools/audit_witness_history.py` | `343a11794b87f92730f6dc4cef4581a22dac8c11` | Separate signed manifest/page/checkpoint history verifier. |
| `src/group_operating_systems/tools/audit_anchor.py` | `45b1bb938e08f8e0c5807040e40a8e6f217630ef` | Independent anchor Protocol/coordinator; no production provider selected. |
| `src/tia/agents/tool_broker.py` | `0d20a6b58cc9facc01e9a8be3e4fd8a1f602d6d9` | Post-entry raw exception hook, caller-facing exception behavior and fixed pre-provider diagnostics. |
| `src/tia/agents/secret_gateway.py` | `68fd84b53cf0758541dffdbd0371d1630e971d13` | Normalized pre-provider denial and exception-context suppression. |
| `src/tia/agents/audit_sink.py` | `e9c66bb7acf0f890dd1426b55e566ae38d01b50e` | FoundationRegistryToolAuditSink metadata construction and append contract. |
| `.github/workflows/tia-agent-tests.yml` | `545b0ca70ea1eb869b0dbba78d97db13b147c76e` | TIA runtime CI workflow contents. |
| `.github/workflows/tia-tool-broker-tests.yml` | `d0afad52fa3fdcd7b1fd75340882ae85f7e28e84` | TIA ToolBroker CI workflow contents. |
| `.github/workflows/phase1-tests.yml` | `adcff4bd340a380e46cfc31a6ed6a9a037dae03a` | Final Enterprise Batch workflow contents. |
| `pyproject.toml` | `f1d86de42fdb3d9c5a797f82afd1cb523d2dd86d` | Declared telemetry-related dependencies. |

## 3. A8 — Failure-domain independence

### 3.1 Logical evidence planes remain distinct

Current main contains distinct:
- SecretAccessAuditEvent and SecretStore/SecretAudit ports;
- Foundation AuditEvent and RegistryRepository;
- Group Tool PreparedGroupToolAuditEvent with local SQLite chain/outbox;
- append witness intent/receipt and separate history-proof models;
- chain anchor Protocol;
- recovery record/manifest/write receipt/checkpoint models;
- Platform Incident Registry and internal notification inbox;
- in-process health/metric registries.

These are logical/source boundaries only. They do not establish distinct physical storage, cloud accounts, regions, processes, identity providers, privileged administrators, signing-key custody, backup/restore operators or monitoring infrastructure.

### 3.2 Group Tool witness and recovery update

PR #1213 revalidated current main and confirms:
- Group Tool broker uses a witnessed append coordinator and Foundation-bound authorizer.
- Factory accepts a caller-supplied witness store and audit connection; it does not provision or select a production witness provider.
- `AuditAppendWitnessStore` exposes point intent/head reads, prepare/finalize and unresolved prepared-intent listing, not authenticated complete committed-history enumeration or cryptographic receipt verification through that runtime contract.
- A separate signed `AuditWitnessHistoryReader` and proof primitives exist, but are not integrated with the append coordinator or a concrete production history provider.
- `AuditAnchorStore` remains a Protocol; no independent production anchor store or administrative failure-domain evidence is established.

PR #1212 / EC-11 revalidation also distinguishes the separate history verifier from a production recovery source. Foundation and Secret recovery coverage remain UNKNOWN / NOT_PROVABLE. A verified reference package is not authorization to restore, replay or unblock append.

### 3.3 Incident, exception and notification boundary

Current source establishes a local Platform Incident Registry and Business-scoped internal inbox capability. The bounded review still does not establish:
- a trusted generic incident-open API for Secret/TIA audit-append exceptions;
- a trusted generic notification-create API for such exceptions;
- an external email/SMS/pager/webhook/chat provider or delivery receipt;
- escalation timers, on-call rota, operator acknowledgement or independent alert transport;
- a distinct account, credential, administrator, backup or restore plane.

Low-level SQLite incident/inbox writes are persistence primitives, not substitutes for an authorized exception boundary. The SLA incident handler is a source-specific workflow and must not be repurposed by fabricating an SLA event.

### 3.4 Corrected Secret denial finding

The stale A8 text said SecretAccessService denial audit append failure could replace AccessDeniedError. Current main has corrected this:
- `_record_denial` catches append failure;
- it logs only a fixed diagnostic code and exception type;
- logger failure is swallowed;
- `_authorize` then raises the intended AccessDeniedError.

This preserves caller-visible denial but is only best-effort local logging. It does not prove durable exception capture, external alert delivery or an independent failure domain. Allowed Secret operations still call the store before appending their outcome event, so post-operation audit failure can leave an executed/read operation with an exception to the caller.

### 3.5 A8 disposition

**A8 remains OPEN — failure-domain independence NOT PROVEN.** The current-main evidence strengthens the logical component inventory and the Group Tool history-proof description, but still does not establish production topology or cross-plane separation.

Required closure evidence remains a versioned deployed-vs-target topology and control-plane inventory covering process/host, provider/region/account, data store, identity, privileged administrators, signing/encryption keys, backup/restore, monitoring/exception transport, and common-mode blast radius. Each relationship must be marked SHARED, SEPARATE WITH EVIDENCE, or UNKNOWN / NOT PROVEN. Do not infer unknown relationships.

## 4. A9 — Metadata minimization and redaction

### 4.1 Positive local protections

Current main confirms:
- `SecretMaterial.__repr__` and `__str__` show `value=<redacted>`.
- `SecretAccessAuditEvent` is a fixed metadata-only dataclass with no secret-byte or provider-payload field.
- Secret denial append failure logs only a fixed failure code and exception type; the raw sink message is not included.
- The Secret gateway exits the exception handler before raising normalized TIASecretAccessDenied; selected integration tests assert no retained `__context__` or `__cause__` for the Foundation and Secret-service branches.
- ToolBroker pre-provider ledger/audit bookkeeping failures use fixed failure code/type diagnostics and preserve the trusted denial. Existing tests characterize these local logger fields and logger failure.

These are bounded positive safeguards, not universal sanitization.

### 4.2 Post-provider hook remains an open raw-exception boundary

Current ToolBroker still:
1. marks invocation `outcome_unknown`;
2. discovers `record_reconciliation_case` structurally with `getattr(adapter, ...)`;
3. passes the original exception object as `error=invocation_error`;
4. chains a reconciliation-hook exception if the hook fails;
5. chains a terminal audit exception if that append fails;
6. re-raises the original invocation exception when hook and terminal audit both succeed.

The selected Option A direction in the 2026-12-09 D02 packet is to retain the existing hook and pass a closed source-specific provider failure descriptor instead of the raw exception. This is a design direction only. D02/D04/D01 and Architecture/Security review remain required; the descriptor has not been implemented by this packet. PR #1207's exact-type descriptor boundary review is source/design evidence, not a runtime redaction change.

A descriptor alone would not sanitize separately chained reconciliation/audit exceptions, the final caller-visible re-raise, or framework tracing and external telemetry.

### 4.3 Event and metadata limits

- The Secret event shape is metadata-only, but direct string fields are not universally constrained to an approved vocabulary/length/format; a fixed dataclass is not a universal field allowlist.
- Foundation AuditEvent retains a free-form `reason`; current TIA Tool audit builds a reason string from task/tool/idempotency/payload-digest/approval/attempt references. Those are not approved as universal cross-class fields merely because the current sink emits them.
- Group Tool canonical JSON/hash proves deterministic serialization/integrity of supplied values, not that values were minimized before serialization.
- Witness receipt, history page, manifest and checkpoint integrity verification does not prove absence of sensitive data.
- PR #1208's provider identifier lifecycle census and PR #1207's descriptor review leave identifier classification, length policy, raw-vs-digest retention and consumers for D04 review. Do not infer byte ceilings from character limits or silently truncate.
- The narrow TIA sentinel test checks selected in-memory TIA/Secret event representations; it does not cover every exception, log, trace, metric, incident, witness, recovery, export or CI artifact.

### 4.4 CI and telemetry boundary

The current inspected TIA agent, TIA ToolBroker and Final Enterprise Batch workflow files do not include artifact upload/download steps. The inspected `pyproject.toml` declares the OpenTelemetry API dependency but does not itself declare an SDK/exporter or crash-reporting package.

These are bounded repository-file observations only. They do not reveal:
- GitHub organization/repository log retention settings or hosted runner internals;
- job-log content/retention or historical artifacts outside the point-in-time artifact query;
- environment-configured OpenTelemetry exporters, framework auto-instrumentation or hosted collectors;
- deployment secrets/variables, external tracing/logging/crash-reporting services or copied artifacts.

Do not claim that CI logs or external telemetry are absent or redacted from these source observations.

### 4.5 A9 disposition

**A9 remains OPEN — end-to-end redaction NOT PROVEN.** Local repr/event-shape and selected logger/exception protections are evidenced. The post-provider raw-exception hook, exception chains, free-form metadata, dynamic adapters and external sinks remain open.

Required closure includes D02 source-specific field allowlists and safe error taxonomy; D04 classification/retention/consumer decisions; D01 exception handling; Architecture/Security hostile-hook and sink review; exact-head sentinel tests across every producer/sink; and authorized inspection of actual runtime telemetry and CI retention configuration. No universal sanitizer or parallel exception queue is approved.

## 5. Cross-finding constraints

- Keep SecretAccessAuditEvent, Foundation AuditEvent, TIA tool invocation audit, Group Tool witness, recovery proof, incident and notification records distinct.
- A source event, witness receipt, history manifest, incident row or local inbox acknowledgement must not be presented as proof of another source's completeness or delivery.
- Preserve caller-visible denial and UNKNOWN/no-blind-replay semantics.
- Do not add witness/approval barriers to routine authorized Group-wide commercial reads, research, comparison, verification, analysis or coordination.
- A8/A9 findings do not authorize a provider, account, credential, key, external alert, export, retention change, restore, replay, append-unblock or production deployment.

## 6. Status

A8/A9 current-main source revalidation only. No application tests were run by this increment. No runtime/test/schema/API/permission/provider/credential/key/telemetry/retention/export/replay/restore/deployment/production behavior changed.

A8 and A9 remain OPEN / NOT ACCEPTED; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN; TIA production integration remains after accepted W7.
