# W1 D05 — injected require_scope input provenance trace (17 December 2026)

**Status:** SOURCE-LEVEL RECONCILIATION ONLY — NOT APPROVED / NOT A RUNTIME BINDING
**Baseline:** `main` at `1519d02bb3e528a9be85c95b494ba93a124ec333`
**Related:** `W1_D05_EC02_INJECTED_REQUIRE_SCOPE_CONSTRUCTION_TRACE_2026-12-15.md`; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_D02_R8_AUTHORIZED_PLATFORM_CALLER_RECONCILIATION_2026-12-17.md`

## 1. Purpose and boundary

This follow-up inspects the current-main source inputs at the previously inventoried injected `require_scope` boundaries. It separates four questions that must not be collapsed:

1. Which actor expression is passed?
2. Where does the permission value come from?
3. Where does the scope value come from?
4. Is the injected authorizer actually constructed/bound to Foundation in a production-reachable composition root?

This is not a new exhaustive AST census. It is a bounded manual source review of the 38 injected call expressions already identified in the caller schedule. The older schedule's line numbers and expressions remain the callsite index. No runtime database, deployment, external factory, identity provider, or active permission catalogue was inspected.

## 2. Permission-input classes found in current source

| Input class | Source pattern | Representative current-main evidence | What can be concluded |
|---|---|---|---|
| Constructor-supplied scalar | `*_permission_ref: str`, `permission_ref: str` | `tasks/application.py:67,82`; `workforce/agent_service.py:55-72`; `tasks/outputs.py:365,393-394`; `tasks/venture_approved_draft_task_creation.py:80,107` | The service receives a permission string from its constructor. Unless the service enforces an exact literal, the actual ID depends on the caller. |
| Constructor-supplied map | `permission_refs: dict/Mapping[str, str]` or status/action map | `legal/service.py:23,31-45`; `operations/query_service.py:79,87-101`; `strategy/venture_intake.py:225,228-235`; `finance/ledger_service.py:17,19-25`; `tasks/sla_clock.py:97,100-107`; `tasks/handoffs.py:527,540-556` | The service may validate required keys and non-empty values, but this alone does not identify the runtime permission IDs or prove catalogue activation. |
| Source-defined map/constants | `self.PERMISSIONS[key]` or a source-enforced map | `ai_group_platform/incident_workflow.py:16,44-64`; `tasks/sla_dead_letter_governance.py:65,92-93`; `ai_group_platform/internal_notifications.py:170,190-217`; `tasks/sla_review_workflow.py:136,153,175-176` | Literal values can be expanded from source, but they remain caller inputs to an injected authorizer. Source literals do not prove active catalogue entries or grants. |
| Fixed source-enforced scalar/map | Exact equality guard or default rejected if changed | `tasks/sla_review_reporting.py:55,68,79,103-104`; `tasks/sla_review_workflow.py:132,136,153,175-176` | The exact source value/map is constrained by code. It still does not prove a Foundation binding or live authorization state. |
| Caller/manifest-derived value | e.g. `manifest.required_permission_ref` | `tools/broker.py:345,357-359` | The call consumes a value carried by a manifest after the broker's local consistency check; it does not establish a Foundation authorizer binding or production factory reachability. |
| Direct Foundation method parameter | `permission` passed to `self.access` | `tools/foundation_context.py` and `group_foundation/application.py` direct-call entries in the bounded schedule | These are separate direct Foundation call paths, not members of the 38 injected Protocol call population. |

## 3. Exact source-enforced permission exceptions

The following exact constraints are source-visible and should not be confused with runtime catalogue evidence:

- `SLAReviewOperationalReportService` accepts only `operations.sla.review.report`.
- `SLAReviewCaseWorkflowService` enforces `claim → operations.sla.review.claim` and `decide → operations.sla.review.decide`.
- `IncidentApplicationService` uses source-defined read/transition permission values in its `PERMISSIONS` mapping; the transition path chooses by target state.
- `InternalNotificationInboxService` uses a source-defined `PERMISSIONS` mapping for read and other notification operations.
- `SLADeadLetterGovernanceService` uses its source-defined `PERMISSIONS` mapping.
- `SLAClockService` validates the constructor-supplied map against its required pause/resume map. This is an input contract, not proof that the IDs exist or are ACTIVE in Foundation.
- `SLAReviewCaseWorkflowService` likewise validates its exact constructor map, but its authorizer remains injected.

For the other map/scalar-backed services, exact key/value expansion must be tied to the actual construction call. A service's accepted key set is not a substitute for the values supplied by a constructor, and a test constructor is not a production composition root.

## 4. Actor and scope provenance

The majority of the 38 calls pass `trusted.principal.employee_id`; a smaller number pass a locally obtained `principal.employee_id`. This establishes the expression at the call boundary only. It does not prove that the context verifier is Foundation's verifier, that the context is an instance-bound `TrustedRequestContext`, or that its session/binding was revalidated by the same FoundationApplication.

Scope arguments fall into these source patterns:

- a caller-supplied `Scope` or `scope` parameter;
- a scope read from a trusted task/proposal/record;
- a scope reconstructed from a persisted domain record;
- a scope assembled from event/envelope fields;
- a Business scope required by a service's local validator.

The caller schedule records the exact expression for each inventoried call. The present pass does not prove that all such scopes were resolved from authoritative Foundation records. In particular, caller-supplied Group/Company/Business tuples must not be promoted to verified scope lineage without the corresponding Foundation lookup evidence.

## 5. Constructor and composition findings

The current-main constructor census remains the stronger reachability evidence:

- 38/38 `require_scope`-bearing classes have test/reference constructor candidates.
- Only three source constructor candidates were found, all inside `build_foundation_group_tool_broker`: `FoundationAuditAppendWitnessAuthorizer`, `FoundationGroupToolAuthorizer`, and `GroupToolBroker`.
- That factory has no direct source caller in the bounded scan and one direct test caller.
- 35 classes have no direct-name constructor candidate in `src/`.
- The bounded scan did not find a direct source constructor for `FoundationApplication` itself.

The 38 count refers to injected `require_scope` call expressions / bindings under the existing census, not 38 proven Foundation invocations and not 38 independent audit producers. The shared Foundation `ScopedAccessMixin.require_scope` is one producer. The source tree does not currently demonstrate a production-reachable Foundation composition root for this injected population. External factories, aliases, reflection, deployment configuration, and runtime wiring remain UNKNOWN.

## 6. What this review does not establish

It does not establish:

- ACTIVE permission catalogue rows, role-permission mappings, workforce assignments, or Business grants;
- production identities, credential verification, session binding, or trusted context issuance;
- Foundation authorizer object identity for any of the 38 injected calls;
- production constructor reachability or external composition;
- durable audit append/commit acknowledgement, denial read-back, reconciliation, or recovery for these calls;
- closure of D02 R8, any of the 11 D05 EC-02 rows, D01 denial visibility/recovery, or W1/#521.

## 7. Required evidence to close each binding

For each candidate binding, obtain an owner-authorized, non-secret evidence record containing:

1. production entrypoint/factory identifier and version;
2. service class and constructor callsite;
3. concrete authorizer implementation and object provenance;
4. context-verifier implementation and trusted actor/session provenance;
5. exact permission ID values supplied at construction or from source;
6. exact scope source and authoritative scope resolution;
7. relevant ACTIVE catalogue/role/assignment/Business-grant snapshot reference;
8. authorization audit transaction boundary and durable acknowledgement/read-back evidence.

Do not include credentials, tokens, raw personal data, or secret provider configuration in the evidence record. Do not create production wiring, permissions, grants, identities, or runtime resources to manufacture closure.

## 8. Disposition

**No status promotion.** The 38 injected bindings remain unproven; D02 R8 remains OPEN; all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D01 durable denial visibility/recovery remains OPEN; W1/#521 remains OPEN / BLOCKING W2. This is a documentation/source-review package only. No production source, schema, migration, permissions, grants, identity, credentials, runtime, provider, cloud resource, or deployment changed.
