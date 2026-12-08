# W1 A2 — Trusted Actor and Exact Scope Current-Main Reconciliation

**Status:** PARTIALLY EVIDENCED / OPEN; NO UNIVERSAL ACTOR OR SCOPE MAPPING APPROVED  
**Inspected main:** d7bcfe77a913391b4bb21c5c99e68304661ee4be  
**Related:** W1_A2_TRUSTED_ACTOR_AND_EXACT_SCOPE_BINDING_RECONCILIATION_2026-12-07.md (draft on PR #1067); D05-W1-EC08-001; D05-W1-EC12-001; D02 cross-class actor/scope matrix

## 1. Identity dimensions and source use

| Identity | Current source/use | Not interchangeable with |
|---|---|---|
| TIA role_id | AgentTaskEnvelope role profile; role-only credential; ToolBroker actor_id fallback; SecretAccessContext.principal_id | Foundation principal_id, employee_id or task-store worker_id |
| Foundation principal_id | TrustedPrincipal after credential verification and internal issuer/subject binding | employee_id, role_id or worker_id |
| Foundation employee_id | TrustedPrincipal; exact worker comparison in policy-bound Foundation authorizer | role_id or attempt_id |
| worker_id | Task-store selected worker and execution context; ToolBroker actor_id on policy-bound calls after Foundation employee equality check | role_id, principal_id or unverified task claim |
| attempt_id | Task-store attempt identity and fencing context; carried in ToolBroker audit | actor identity |
| task_id / correlation_id / request_id | Work and trace identities | authenticated actor |
| approval_ref | Exact approved action/scope/payload reference | executor identity |

Foundation TrustedPrincipal explicitly separates principal_id and employee_id. Do not collapse these fields.

## 2. Concrete Foundation identity evidence

FoundationAgentCapabilityAuthorizer:
- obtains a fresh role credential for role-only tasks;
- obtains a worker-specific credential for policy-bound tasks;
- authenticates through Foundation with the exact task Scope;
- for worker-bound tasks, checks authenticated principal.employee_id equals the selected worker_id;
- checks each capability against Foundation using the same task Scope;
- revokes the temporary Foundation session in finally.

AgentExecutionService requires immutable execution policy, selected worker_id, attempt_id and a live lease validator for policy-bound execution. It invokes authorize_for_worker before constructing AgentExecutionContext.

The repository includes concrete tests in tests/test_tia_foundation_authorizer.py. They build FoundationApplication with an in-memory identity binding and credential verifier and test authenticated employee resolution, exact worker equality, wrong worker/role/scope, inactive/missing grants, role assignment, revoked grants, credential replay/lifetime and session closure.

build_tia_agent_runtime composes FoundationAgentCapabilityAuthorizer into the task worker and ToolBroker. It also composes FoundationModelUsageActorResolver into the model usage audit relay when the routed executor has a usage guard. This is an in-repository composition builder, not proof of a live production queue worker, external launcher or deployment.

## 3. worker_identity_verified is a contextual gate, not proof

AgentExecutionService sets AgentExecutionContext.worker_identity_verified to whether task.execution_policy is present, after the injected authorizer returns. This boolean is consumed by ModelProviderAdapterRegistry alongside:
- exact task execution policy and allowed worker ID;
- attempt_id;
- fencing_generation;
- lease_validator and current-attempt validation.

Therefore the previous A2 draft's statement that this field has no downstream consumer was incorrect. The field is a downstream gate, but its value alone does not prove Foundation authentication or employee equality. The trust chain depends on the concrete FoundationAgentCapabilityAuthorizer being wired and on AgentExecutionService/lease validation being the context-construction boundary.

tests/test_tia_model_provider_registry.py manually constructs contexts with worker_identity_verified=True and a static lease validator. Those tests prove provider-registry policy/lease gating, not Foundation identity authentication. No evidence authorizes treating the boolean as a portable credential or cryptographic assertion.

## 4. Source-specific actor semantics

- Policy-bound ToolBroker calls use context.worker_id as actor_id after the worker-specific authorizer has authenticated a Foundation principal whose employee_id exactly matches that worker ID; attempt_id is carried separately.
- Role-only ToolBroker calls use context.role.role_id as actor_id. This is workload-role metadata, not a human employee_id or Foundation principal_id.
- FoundationModelUsageActorResolver resolves authenticated employee_id for model-usage outbox actor identity. Its worker-specific method uses get_credential_for_worker and requires employee_id == worker_id. This is a separate stream.
- SecretAccessContext uses role_id as principal_id with an exact Business scope key. SecretAccessAuditEvent is separate from Foundation and TIA tool audit streams.
- The integrated EC-12 Broker→Gateway→Secret probes use a sequenced fake authorizer. They do not prove the full concrete Foundation identity path through ToolBroker end-to-end.

Do not relabel role_id as employee_id/principal_id. Do not infer employee identity from task-store claims alone.

## 5. Exact scope evidence

- AgentTaskEnvelope carries structured Group/Company/Business Scope.
- FoundationAgentCapabilityAuthorizer passes the same Scope to authenticate_virtual_agent and check_scope_access_as.
- Worker-bound model-usage actor resolution requires exact Group/Company/Business scope.
- TIASecretGateway requires a Business ID and exact (alias, business:<id>) mapping.
- FoundationRegistryToolAuditSink converts Scope to an opaque scope_key using Business, else Company, else Group.

These are source-specific bindings. No universal cross-stream scope resolver or proof that the opaque scope keys are interchangeable is established. SecretAccessContext currently carries the Business key, not Group/Company IDs; do not silently widen it.

## 6. Remaining A2 evidence

1. Establish the exact production context-construction and runtime composition boundary; the builder alone does not prove deployment reachability.
2. Prove full real Foundation→AgentExecutionService→ToolBroker→SecretGateway→audit integration, including append failure and actor/scope read-back.
3. Prove no production caller can bypass the concrete Foundation authorizer by manually constructing AgentExecutionContext or setting worker_identity_verified.
4. Establish exact Foundation audit actor/scope/append semantics and role-only workload actor semantics.
5. Reconcile identity continuity across task claim, worker, attempt, ToolBroker audit, SecretAccessAuditEvent, model-usage outbox, provider receipts and recovery records.
6. Establish any cross-stream scope binding only through a versioned authoritative resolver and positive/negative tests; no string parsing or prefix matching.

## 7. Disposition

Preserve existing source-specific actor and scope fields. Do not introduce a universal actor/scope field or parser, new principal, credential, permission or runtime bridge in this reconciliation. Any consolidation requires D02/D05 and Architecture/Security review.

No runtime changes or tests were made. The latest exact-head enterprise batch on PR #1091 passed 1,007 tests (run 48069342440); this is prior CI baseline evidence only.

A2 remains PARTIALLY EVIDENCED / OPEN. D02/D05 and W1/#521 remain OPEN / NOT ACCEPTED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
