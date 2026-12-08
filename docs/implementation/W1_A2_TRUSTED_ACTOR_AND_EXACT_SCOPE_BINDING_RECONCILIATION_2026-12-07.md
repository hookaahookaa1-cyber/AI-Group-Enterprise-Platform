# W1 A2 Trusted Actor and Exact Scope Binding Source Reconciliation

**Date:** 2026-12-07  
**Status:** Bounded source reconciliation — DRAFT / NOT ACCEPTANCE  
**Inspected branch:** docs/w1-d02-d05-current-main-reconciliation-20261207  
**Sources:** src/tia/agents/contracts.py; src/tia/agents/execution.py; src/tia/agents/foundation_authorizer.py; src/tia/agents/secret_gateway.py; src/tia/agents/tool_broker.py; src/group_foundation/trusted_identity.py; src/tia/agents/task_store.py; tests/test_tia_foundation_secret_gateway.py; tests/test_tia_ec12_broker_gateway_integration_probes.py.

## 1. Identity types are distinct

The inspected code contains separate identity dimensions; none should be substituted for another without a source-backed binding:

| Identity / reference | Current source and use | What it does not prove |
|---|---|---|
| TIA role_id | Immutable AgentTaskEnvelope.role_id; resolves AgentRoleSpec; supplied to Foundation authenticate_virtual_agent; passed to SecretAccessContext.principal_id; adapter actor_id on ordinary ToolBroker calls | Not a verified human/employee ID, not Foundation principal_id, and not proof of the currently authenticated worker |
| Foundation principal_id | TrustedPrincipal.principal_id produced after credential verification and internal binding resolution; not persisted in AgentExecutionContext or forwarded by ToolBroker in the inspected path | Not interchangeable with employee_id or role_id |
| Foundation employee_id | TrustedPrincipal.employee_id; concrete worker-bound authorizer checks it equals claimed worker_id | Not the role ID or principal ID |
| worker_id | Task-store selected worker; carried through AgentExecutionContext for policy-bound task; passed to ToolBroker audit actor_id in preference to role_id | A task-store claim alone is not authenticated identity; must be matched to Foundation employee_id |
| attempt_id | Task-store attempt identity carried with worker and fencing generation; included in ToolBroker audit metadata | Not an actor identity |
| task_id / correlation_id / request_id | Work-item and trace/reference identities in AgentTaskEnvelope | Not authenticated actor identifiers |
| owner / human approval reference | Approval verifier checks exact task/action/scope/payload digest before external effect | Approval reference is not the executor's identity |

The Foundation trusted identity model explicitly separates principal_id and employee_id in TrustedPrincipal and resolves external issuer/subject through an internal binding. The TIA role catalog remains a workload role/capability profile, not a human identity directory.

## 2. Concrete worker identity binding

For policy-bound tasks:
1. AgentExecutionService requires worker_id and attempt_id, validates worker membership in immutable execution_policy, and checks the exact task/worker/attempt/fencing tuple through the lease validator.
2. FoundationAgentCapabilityAuthorizer.authorize_for_worker checks the worker is the primary or approved alternate, the role is allowlisted and equals task.role_id, and obtains worker-specific credentials through get_credential_for_worker(worker_id, role_id).
3. It authenticates the credential with Foundation using the role and task scope.
4. It explicitly compares authenticated context.principal.employee_id to worker_id; mismatch is denied.
5. ToolBroker re-authenticates immediately before each tool call via authorize_tool and repeats the worker-specific credential and employee match.

This is a substantive source-backed binding for the concrete authorizer path. However, the AgentExecutionContext field worker_identity_verified is set by AgentExecutionService to (task.execution_policy is not None) after the injected authorizer returns. It is therefore a contextual flag based on policy-bound execution, not an independent cryptographic proof or a portable identity assertion. Consumers must not treat the boolean alone as proof; the trust chain is the concrete authorizer plus exact task policy and lease tuple.

## 3. Role-only authorization path remains distinct

For tasks without execution_policy:
- AgentExecutionService rejects worker_id and attempt_id.
- FoundationAgentCapabilityAuthorizer.authorize obtains a role-only credential via get_credential(role_id), authenticates it with Foundation at task scope and checks each mapped capability.
- The resulting Foundation principal/employee are not copied into AgentExecutionContext.
- ToolBroker audit actor_id falls back to context.role.role_id.
- The gateway's SecretAccessContext uses context.role.role_id as principal_id.

Thus role-only execution has an authenticated workload authorization step, but the TIA audit/Secret policy actor key remains role metadata, not the Foundation principal or employee. This distinction is explicit in code and must remain visible in source-specific audit maps. No universal actor ID can be inferred.

## 4. Secret gateway exact Business binding

The gateway:
- requires AgentExecutionContext;
- requires secret.read in both task-authorized capabilities and role capabilities;
- requires task.scope.business_id;
- constructs the exact key business:{business_id};
- looks up the exact (alias, scope_key) pair from composition-time TIASecretGrant mappings;
- performs a fresh Foundation authorize_tool call;
- then invokes SecretAccessService with principal_id=role_id and scope_key=business:{business_id}.

The SecretAccessService policy is a second deny-by-default gate. It is not a replacement for Foundation authorization. The current mapping is exact for Business, but the SecretAccessContext does not carry Group or Company IDs. Do not infer those from the opaque Business key or silently widen the scope. Any future full Group/Company/Business identity linkage needs a versioned, authoritative resolver and explicit source contract.

## 5. Scope and actor evidence boundaries

AgentTaskEnvelope validates a Scope with non-empty Group, Company and Business identifiers. The concrete Foundation authorizer passes the same task.scope to authenticate_virtual_agent and check_scope_access_as. The worker identity comparison is exact string equality against employee_id.

Current ToolBroker audit metadata includes task scope object, actor_id (worker_id or role_id), attempt_id, task_id and correlation_id. This is richer than Foundation AuditEvent's opaque scope_key and is a TIA-native source record; it is not proof that Foundation audit contains the same fields or identity semantics.

Current SecretAccessAuditEvent uses SecretAccessContext's role_id and Business scope key. It is separate from Foundation and ToolBroker audit streams. No automatic cross-stream actor equivalence is established.

## 6. Evidence present and gaps

### Present source evidence
- TrustedPrincipal has distinct principal_id, employee_id, issuer and subject.
- Worker-bound authorizer uses a dedicated worker credential provider method and checks authenticated employee_id == worker_id.
- Task policy binds primary/alternate worker and role allowlist.
- Task store persists selected_worker_id and last_attempt_id and maintains append-only attempt events.
- ToolBroker records worker_id (or role_id for non-worker tasks) and attempt_id.
- Secret gateway binds alias to exact Business key and uses role_id as Secret policy principal.
- Existing gateway tests exercise fake authorizers and exact Business alias mismatch; they do not exercise concrete identity-binding end-to-end.

### Open A2 evidence
1. Concrete FoundationAgentCapabilityAuthorizer tests with real test Foundation identity binding store and worker credential provider: valid worker, wrong employee, wrong issuer/subject binding, inactive binding, wrong role, wrong Group/Company/Business, expired/replayed credential, missing worker credential method.
2. Prove which Foundation principal_id and employee_id are emitted in Foundation authentication/authorization audit events and whether exact scope/action survives append failures. Current TIA context does not retain these IDs.
3. Prove role-only credential maps to the intended workload principal and employee, and decide source-native actor semantics for TIA audit and SecretAccessAuditEvent; do not relabel role_id as employee/principal.
4. Verify worker/attempt audit identity across task claim, AgentExecutionContext, ToolBroker audit, adapter arguments, model-usage outbox and recovery records. Existing README/history indicates adapter actor_id is role metadata on ordinary calls, while policy-bound ToolBroker audit actor_id is worker_id; these are different source semantics.
5. Establish an authoritative versioned scope binding across Foundation Scope, TIA Scope, Secret Business key and producer-specific opaque scope_key values. Positive and negative tests must prove no parsing, prefix matching, stale fallback or scope widening.
6. Establish if Group and Company are required in Secret audit/policy scope. Current SecretAccessContext only carries role principal and Business scope key; no source evidence authorizes adding fields or deriving them.
7. Verify AgentExecutionContext.worker_identity_verified is not consumed as standalone proof by any downstream authorization/audit boundary; if used as proof, replace with source-verifiable binding only after accepted contract.

## 7. Status and guardrails

A2: PARTIALLY EVIDENCED / OPEN. The concrete policy-bound authorizer has a strong worker-to-Foundation employee equality check. It does not collapse role_id, principal_id, employee_id, worker_id, attempt_id or owner identity into one actor. Role-only TIA and Secret audit actor fields remain role metadata. Exact Business binding exists in Secret gateway, but Group/Company equivalence and cross-source resolver are not proven.

No tests were executed during this review. No runtime/API/schema/permission/provider/credential/key/retention/bridge/replay/restore/deployment/production change is authorized. Do not add a new universal actor field or scope parser. Keep group-wide commercial knowledge sharing frictionless; audit identity completeness is not an access-control gate.

W0 ACTIVE / NOT CLOSED. W1/#521 OPEN / BLOCKING W2. W2–W7 NOT ACCEPTED. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7.
