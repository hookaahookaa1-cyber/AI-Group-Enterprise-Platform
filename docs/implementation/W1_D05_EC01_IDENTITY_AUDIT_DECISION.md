# D05 Decision Record — W1-EC-01 Identity, Authentication & Session Audit

**Decision ID:** D05-W1-EC01-001  
**Date:** 2026-12-04  
**Authority:** Owner-delegated interim D05 decision authority under DEC-AUTH-001; departmental allocation DEC-W1-001  
**Status:** APPROVE-WITH-CONDITIONS — policy-class boundary only  
**Scope:** W1-EC-01 only; no disposition of EC-02 through EC-11  
**Evidence baseline:** bounded producer inventory `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`; inspected current-main producer paths `src/group_foundation/application.py`, `request_boundary.py`, and `workforce_identity.py`.

## 1. Decision

Approve **W1-EC-01 Identity, Authentication & Session** as a standalone policy event class, separate from W1-EC-02 Access, Permission & Authority Changes.

The class covers attributable metadata for:
- workforce and workload authentication outcomes, including credential-verification failure, inactive/unregistered principal denial, assignment denial, and successful authentication/session creation;
- identity-session lifecycle, including self/admin/bulk/boundary-validation revocation and session inventory access;
- external identity binding and active/inactive state transitions;
- workforce principal identity lifecycle transitions (such as active, suspended or revoked) insofar as they describe the identity's own lifecycle.

This is a policy-class boundary disposition, not approval of a final event schema, producer mapping, complete event coverage, witness requirement or runtime implementation.

## 2. Boundary with EC-02

The event `access.revoke.identity_lifecycle` describes a permission-grant revocation caused by an identity lifecycle transition. Its governed subject is the permission/authority change, so it belongs to the proposed EC-02 policy boundary, not as a second EC-01 event. It may be correlated to the EC-01 identity transition using supported identity/correlation references. Preserve both source events; do not merge or double-count them.

EC-01 does not approve or redefine permission grant/revocation policy, emergency/temporary grants or role-permission changes. Those remain within EC-02's pending D05 disposition.

## 3. Source-of-record and attribution requirements

1. Preserve the source Foundation `AuditEvent` and its event_id, actor_id, action, resource_type, resource_id, scope_key, outcome, occurred_at and correlation_id where present. The current envelope does not establish a policy-class ID, schema version, stream/sequence or complete-history cursor.
2. Preserve whether the actor is a validated employee/principal or the system boundary. For credential attempts where identity cannot be established, a generic SYSTEM actor and non-identifying attempt reference may be appropriate; do not invent an identity.
3. Keep exact principal, employee, session and external-binding references only where needed for accountability. Do not log credential values, access tokens, session secrets, CSRF tokens, private keys or raw authentication material.
4. Keep authentication, session, external identity and workforce identity lifecycle source actions distinguishable. Correlate related events only when a trusted correlation/causation reference exists.
5. The source inventory is bounded to inspected paths, not a repository-wide census. Until D02 completes call-site and denial-path enumeration, coverage claims remain UNKNOWN / NOT_PROVABLE.

## 4. Required outcome coverage

The policy objective includes successful and unsuccessful authentication and lifecycle operations. D02 must map:
- authentication failure vs known policy/identity denial vs successful authentication;
- workload credential/replay-protection failure, inactive/non-virtual principal denial and missing role/scope assignment;
- session creation, revocation, inventory access, missing session and unauthorized inventory/revocation attempts;
- external identity binding and activation/deactivation, including the linked session revocations;
- identity lifecycle transition and associated permission-grant/session revocations.

Do not collapse a known denial into generic provider/system failure. Do not infer that absence of a success event proves authentication was never attempted. If audit append fails and the source cannot establish the terminal state, preserve the denial/action result where known and separately record the evidence failure; ambiguous post-effect outcomes remain UNKNOWN.

## 5. Bounded source observations and conditions

The inspected current-main code shows:
- `FoundationApplication.authenticate` and `authenticate_virtual_agent` record failure/denial events for credential verification, inactive identity/principal and assignment rejection. Successful session creation and its audit event are written in one repository transaction.
- `RequestBoundary` records a missing-credential failure and a generic request-boundary denial without trusting caller identity or error text. These paths must be mapped distinctly; a generic boundary denial is not a substitute for a specific authentication failure classification.
- Session self/admin/bulk/boundary-validation revocation and external-identity state changes append audit records within repository transactions. Durable atomicity depends on the selected repository adapter; in-memory behavior is not proof of production durability.
- `WorkforceIdentityLifecycle.transition` updates identity status, revokes grants and records `access.revoke.identity_lifecycle` plus `identity.lifecycle.transition` within a repository transaction.

Conditions:
1. D02 must enumerate every authentication/session/external-identity/identity-lifecycle producer and denial branch, including generic request-boundary events, and map each to EC-01 or its related class with source provenance.
2. D02 must fault-test audit append failure for failed authentication, denied workload authentication, session create/revoke, external binding/state changes and identity lifecycle transitions. Preserve known denial; never report successful authentication or lifecycle mutation without the required terminal evidence. If effect/commit is ambiguous, report UNKNOWN.
3. D02 must distinguish the identity lifecycle event from linked permission-grant revocations (EC-02) and session revocations (EC-01), preserving correlation and atomicity evidence.
4. D02 must verify credential/token/session/CSRF material and raw authentication inputs never enter audit events, logs, traces, exception text, metrics or test output.
5. D01 must define operational treatment for authentication/session audit append failure and ambiguous lifecycle transitions without inventing paging, response-time, retry, retention or RTO/RPO values.
6. D04 must advise on access to historical identity/session audit records and records lifecycle. No access permission or retention value is granted here.
7. Architecture/Security must review trust boundaries, actor attribution and transactional failure semantics; AD-040 must independently assure the design and evidence.

## 6. Explicit exclusions and reserved authority

This decision does not:
- disposition EC-02 through EC-11;
- approve a full event taxonomy, event envelope/schema, adapter, witness or Foundation-to-witness bridge;
- set severity, sensitivity tier, mandatory witness coverage, retention, legal hold, deletion or data residency;
- grant session inventory/history permissions or change any access-control policy;
- approve credential/key custody, authentication provider, KMS/HSM, production infrastructure or paid service;
- authorize runtime/schema/API implementation, replay, restore, deployment, production activation or phase acceptance;
- transfer Owner/CEO reserved authority for identity administration, privileged identity binding or break-glass recovery.

**Disposition:** EC-01 is approved with the conditions in §5. Its technical and operational controls remain gated. EC-02–EC-11 remain pending D05 disposition, and W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.
