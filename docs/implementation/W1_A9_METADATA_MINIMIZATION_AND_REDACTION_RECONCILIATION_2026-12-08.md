# W1 A9 — Metadata Minimization and Redaction Reconciliation

**Date:** 2026-12-08  
**Status:** Existing local protections source-mapped; end-to-end redaction evidence OPEN / NOT PROVEN  
**Branch:** `docs/w1-d02-d05-current-main-reconciliation-20261207`  
**PR:** #1067 (Draft)  
**Scope:** SecretAccess, TIA secret gateway/ToolBroker, Foundation and Group Tool audit representations, witness envelope, recovery pages/manifests/checkpoints, errors/exceptions, operational exception metadata, logs/traces/metrics and test output. Source inspection only.

## 1. Executive disposition

**A9 remains OPEN.** The repository has limited local safeguards and characterization tests, but no executed, complete, exact-head redaction suite covering every required boundary.

The D02 v1.1 contract's metadata-only rule prohibits secret bytes, plaintext credentials, tokens, private keys, retrieved material, secret-bearing request bodies, provider response bodies and raw/unredacted provider exception text. It requires absence from SecretAccessAuditEvent and append receipts; Foundation/TIA audit and operational exception metadata; logs, traces, metrics, test failure output and caller-facing exceptions; and historical pages, manifests, exports and reconciliation evidence. Required scenarios include success, denial, denial-append failure, provider failure, UNKNOWN, read/list, wrapper exceptions and exception-channel failure.

Source-backed positive findings:
- `SecretMaterial.__repr__` and `__str__` replace the value with the literal `<redacted>`.
- `SecretAccessAuditEvent` is currently a fixed metadata-only dataclass; it has no secret-value or provider-payload field.
- `InMemorySecretAuditStore` stores event objects, not secret bytes.
- The TIA integration characterization test injects `ec12-secret-sentinel` into the in-memory secret store and checks that its representation is absent from TIA audit and Secret audit event representations on selected success and adapter-failure paths.
- Group Tool witness serialization canonicalizes a supplied envelope; this proves deterministic serialization, not that the supplied fields have been safely minimized or redacted.

Material gaps:
- No universal sanitizer, field allowlist enforcement or typed safe-error boundary was established across all producer/consumer paths.
- The Secret event dataclass's string metadata fields are not constrained to an approved vocabulary/length/format beyond the SecretReference/context checks; actor/action/outcome/version and direct event construction are not proven safe against embedded sensitive text.
- The existing sentinel assertion covers only two in-memory event collections. It does not inspect exception messages/causes, logs, traces, metrics, provider payload/response snapshots, incident/inbox metadata, witness receipts/envelopes, recovery pages/manifests/checkpoints, exports or reconciliation artifacts.
- D02 explicitly says current tests are local reference evidence and do not prove all-boundary production minimization.
- No redaction test suite was run in this A9 increment. The test file was inspected only.

## 2. Source inventory

| Boundary | Source-backed behavior | Redaction assurance / gap |
|---|---|---|
| Secret material object | `src/group_foundation/secrets.py`: `SecretMaterial` stores bytes in private `_value`; `repr`/string prints IDs/scope/version and `value=<redacted>` | Positive local safeguard. Direct access through `.value` is intentional for authorized consumers; repr redaction does not protect arbitrary serialization, debugger, memory dump or custom logging |
| Secret audit event | `SecretAccessAuditEvent(actor_id, secret_id, scope_key, action, outcome, version_id, occurred_at)` | Fixed metadata shape, no secret bytes/payload field. No universal constructor/field allowlist or format validation on every field; arbitrary event construction remains possible |
| Secret audit sink | `InMemorySecretAuditStore.record` appends the event object | Metadata-only by current event shape; in-memory test/development reference only; no production sink/redaction pipeline |
| TIA gateway / ToolBroker | `tests/test_tia_ec12_broker_gateway_integration_probes.py` uses sentinel secret and `_assert_no_secret_leak` checks `repr(self.audit.events) + repr(self.secret_audit.events)` | Limited test-only check for two collections. Test fake adapter intentionally receives the secret; assertion does not cover adapter request logs, response payloads, exception text, logs/traces/metrics or production wrappers |
| TIA audit event | Test sink records kwargs supplied by ToolBroker; source event paths include started/completed/outcome_unknown and related metadata | No general sanitizer or comprehensive field-level audit allowlist established by inspected path; raw request/response payload exclusion needs boundary-specific proof |
| Foundation AuditEvent | Foundation model fields are action/resource/actor/scope/outcome/reason/time/correlation | `reason` is free-form and must not be presumed safe; prior A7/A8 reconciliation excludes raw reason from witness envelope/fingerprint by default. No universal sanitizer across Foundation producers was established |
| Group Tool audit | `PreparedGroupToolAuditEvent` includes source-specific identity/scope/tool/idempotency/digest/outcome/approval/hash/schema/stream metadata | Canonical hash/serialization protects determinism/integrity of supplied values; it is not redaction. Payload digest is not proof the original payload is absent from logs or exceptions |
| Witness envelope/receipt | `audit_witness.py` canonicalizes envelope JSON and returns typed receipt with identity/hash/state/version | No semantic field allowlist/redaction validation is established by canonical JSON alone. Need negative tests against secret-bearing envelope fields and receipt metadata |
| Recovery pages/manifests/checkpoints | Recovery models/readers validate source, hash, manifest/checkpoint/signature relationships | Integrity verification does not imply content minimization. No complete sentinel scan across pages/manifests/checkpoints/exports was established |
| Errors and exceptions | Secret service and gateway raise/wrap exceptions; provider errors can propagate through caller wrappers | No universal typed safe-error mapper or raw-exception redaction guarantee established. D02 prohibits raw/unredacted exception text |
| D01 incident/inbox | Existing incident and internal-notification models carry operational metadata | No Secret exception source-neutral producer contract is accepted; no evidence that exception strings/payloads are redacted before persistence |
| Logs/traces/metrics | Local health/metrics abstractions exist; repository evidence does not show an exhaustive instrumentation inventory for these secret paths | NOT PROVEN; absence of a discovered log statement is not proof no framework/adapter captures values |
| Test output | TIA probe assertions inspect event repr in selected cases | No suite-level scan of captured stdout/stderr, assertion diffs, tracebacks, pytest/JUnit artifacts or CI logs was executed |
| Exports/reconciliation | A7 found no general Foundation history export API in the inspected facade; other export surfaces were not exhaustively mapped | Do not claim exports are absent or safe; no full export/reconciliation sink inventory or redaction test is proven |

## 3. Required metadata allowlist and prohibited content

The current D02 allowlist is a policy requirement, not a claim that every producer enforces it. Retain only the minimum trusted actor/principal reference, minimized secret alias/reference, exact scope, action, normalized outcome, timestamp, stable event/operation/stream identity, sequence, trusted correlation/causation references and necessary version reference.

Prohibited from events, receipts, logs, traces, metrics, errors, incident metadata, test snapshots, historical pages, manifests, exports and reconciliation evidence:
- secret bytes or retrieved secret material;
- plaintext passwords, API credentials, bearer/session tokens and private keys;
- secret-bearing request bodies or provider response bodies;
- raw/unredacted provider exception text;
- any duplicated business payload or credential-bearing diagnostic detail not required by an approved contract.

A metadata-only shape is necessary but not sufficient: actor/resource/scope references and error reason strings can themselves contain sensitive or identifying material. Apply bounded, source-specific validation and minimize references; do not silently truncate or rewrite source evidence in a way that destroys provenance. If a field's safety cannot be established, omit it from the proposed envelope or mark the evidence gap; do not copy it by default.

## 4. Existing test evidence — exact scope and limitations

### 4.1 TIA integration characterization

`tests/test_tia_ec12_broker_gateway_integration_probes.py` defines:
- `_assert_no_secret_leak`: concatenates repr of TIA audit events and Secret audit events and asserts the literal sentinel `ec12-secret-sentinel` is absent.
- Successful retrieval test: the fake adapter receives the sentinel bytes; both audit event collections are checked for absence.
- Adapter-failure/UNKNOWN test: both audit event collections are checked for absence before and after same-key replay rejection.

This is meaningful narrow evidence that the selected audit event reprs do not contain that exact sentinel in those test scenarios. It does **not** establish absence of arbitrary secret values, tokens, private keys, provider bodies or exception text in all sinks. Other tests in that module characterize denial and audit failure behavior but do not run the sentinel assertion in every branch.

### 4.2 Secret object and focused tests

`SecretMaterial` source redacts its value in `repr` and `str`. The existing technical assessment reports focused tests for denial, JIT retrieval, version lifecycle, resource scope, redaction and the two authorization gates, including assertion that secret bytes are absent from event representation. The exact focused test source files were not all located in this bounded fetch; this document does not infer their full assertions or report them as executed.

### 4.3 Execution status

- Source and test files inspected; no application tests executed in this increment.
- No exact-head test count, exit status or CI output is claimed.
- Historical test descriptions and the existing D02 assessment are not current execution evidence.
- No production provider or production logging/telemetry environment was exercised.

## 5. Required A9 conformance matrix

These are closure requirements, not tests claimed to exist or pass.

| Test family | Injected data / boundary | Required assertions |
|---|---|---|
| MIN-01 Secret event | Distinct sentinel secret bytes, password, bearer token and private-key marker | None appear in event fields, repr, serialization, append request or receipt |
| MIN-02 Secret lifecycle | Stage/write, activate, retrieve, list, retire, not-found and policy denial | Allowlisted metadata only; no secret material or provider body |
| MIN-03 append failures | Denied-event append rejection and committed-but-lost acknowledgement | Original denial preserved; append exception text and secret absent from caller errors, audit and operational exception metadata |
| MIN-04 provider failure | Provider raises exception containing a secret sentinel and response body | Caller receives only approved normalized error; raw exception/body absent from audit, logs, traces, metrics and incident metadata |
| MIN-05 UNKNOWN | Provider effect or terminal audit acknowledgement ambiguous | UNKNOWN and stable IDs preserved; no raw provider details or secret-bearing payload |
| MIN-06 TIA wrapper | Every local gateway rejection, Foundation denial, Secret denial, adapter timeout and wrapper failure | Correct source remains distinct; secret/token/private key absent from all caller-facing exception chains and broker audit |
| MIN-07 Foundation | EC-01/EC-02 denial, audit append failure, free-form reason and resource metadata | Allowlist applied; reason/raw exception cannot carry unredacted payload into audit |
| MIN-08 Group Tool witness | Secret-bearing event/envelope fields, payload, digest metadata and lost prepare/finalize responses | Rejected or safely minimized before canonicalization; receipt contains only approved references; no raw envelope leakage |
| MIN-09 Recovery | Secret sentinel in page, manifest, checkpoint, verification error and export | No prohibited material in serialized records, errors or reconciliation output; source completeness/integrity remains distinct from redaction |
| MIN-10 D01 exception | Exception-channel success, rejection and lost acknowledgement | Only source IDs, exact scope, normalized category and trusted correlation; no raw exception, token, secret or payload |
| MIN-11 telemetry | Inject sentinel into all failure paths | Captured structured logs, traces, metrics, exception trackers and CI artifacts contain no prohibited data |
| MIN-12 test diagnostics | Assertion failure, traceback, stdout/stderr, junit/CI artifact | No sentinel or raw exception/provider body is emitted |
| MIN-13 export/history | Bounded pages, manifests, export and reconciliation output | Only approved metadata; exact scope preserved; no secret material; no claim of completeness without A7 proof |

For every test, retain the exact source/contract version, injected sentinel, sinks observed, command/environment, exact HEAD, result and captured output. Use distinct sentinels for each prohibited category so a test cannot pass because only one value was searched.

## 6. Remediation sequencing and decision boundaries

1. D02 must approve the versioned source-specific field allowlists and safe error-category mapping; do not add a universal sanitizer that silently mutates source records or destroys provenance.
2. Inventory every producer and sink for each event family, including wrappers, framework logging, traces, metrics, exception capture, incident metadata, witness, recovery and export.
3. Define the redaction/validation boundary before serialization or external persistence, with source-native IDs and exact scope preserved.
4. Add exact-head fault-injection and output-capture tests for every matrix family above.
5. Have Architecture/Security review coverage and failure-path leakage; AD-040, if formally appointed, independently challenges evidence completeness. No independent assurance is claimed here.
6. Do not implement schema/API/provider/logging/telemetry/retention changes under this documentation-only increment.

## 7. Guardrails

- Keep Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent, SecretAccessAuditEvent, TIA application audit and D01 operational exception records distinct.
- Do not fabricate a Secret event for a pre-Service TIA/Foundation denial.
- Preserve denial semantics and UNKNOWN outcomes; do not suppress evidence failures or leak raw exception text to compensate.
- Do not create a parallel exception queue, duplicate effect journal or low-level persistence workaround.
- Do not add approval friction to routine authorized Group-wide commercial reads, research, comparison, verification, analysis or coordination. A9 concerns minimizing sensitive metadata, not restricting normal commercial collaboration.
- No runtime/schema/API/permission/provider/credential/key/retention/backup/restore/replay/notification/deployment/production change is authorized by this document.

## 8. A9 close criteria

- [ ] Approved source-specific field allowlists and normalized error taxonomy.
- [ ] Exhaustive producer/sink inventory for events, receipts, errors, exceptions, incident metadata, logs, traces, metrics, pages, manifests, checkpoints, exports, reconciliation and test artifacts.
- [ ] Exact-head sentinel tests for success, denial, denied-append failure, provider failure, UNKNOWN, read/list, wrapper and exception-channel failures.
- [ ] Test outputs and captured telemetry are included, not only event reprs.
- [ ] Negative assertions prove absence of secret bytes, credentials, tokens, private keys, request/response bodies and raw exception text.
- [ ] Tests pass on the exact reviewed head and limitations of fake/in-memory adapters are explicit.
- [ ] Architecture/Security review and any reserved Owner decisions are recorded.

**Conclusion:** A9 source inventory completed for this bounded review; local repr/event-shape safeguards and a narrow TIA sentinel assertion are evidenced, but all-boundary redaction and production minimization are **NOT PROVEN**. A9 remains **OPEN**.
