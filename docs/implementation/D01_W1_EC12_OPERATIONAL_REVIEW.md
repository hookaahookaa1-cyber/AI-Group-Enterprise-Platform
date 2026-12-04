# D01 Review Record — EC-12 Secret Audit Operational Handling

**Decision ID:** D01-W1-EC12-001  
**Date:** 2026-12-04  
**Authority:** DEC-AUTH-001 interim departmental decision-surrogate delegation; D01 responsibility allocation under DEC-W1-001  
**Status:** ACCEPT-WITH-CONDITIONS — D01 operational handling only  
**Reviewed contract:** D02-W1-EC12-001, `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md`  
**Scope:** Operational handling for F-01 (ambiguous post-mutation outcome) and F-02 (denial-evidence append failure). This is not acceptance of the full cross-department contract.

## 1. Mandate and evidence reviewed

The D01 mandate in the AI Group Organizational & Leadership Manual §11 assigns D01 workflow coordination, task/status visibility, operational bottleneck detection, process documentation and operational performance reporting. It permits operational coordination and process-improvement proposals; material conflicts or decisions outside remit are escalated to the CEO.

The review inspected:

- D05 policy decision `D05-W1-EC12-001`, especially §§3, 5 and 6.
- D02 technical contract `D02-W1-EC12-001`, especially §§2, 3.2–3.3, 4, 6 and 7.
- `D01_SLA_SCAN_REFERENCE_OPERATIONS_RUNBOOK.md` §5, which requires preservation of event identity and uncertainty and prohibits blind replay of unknown writes.
- `W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md` §§1–5, which distinguishes unknown outcomes, requires exact-scope authorization, preserves stable identities and separates incident coordination, execution, evidence custody, independent review and Owner decisions.
- Existing operational systems: `platform_incidents` and its trusted incident workflow; `platform_event_outbox` for delivery/dead-letter state; and `platform_internal_notifications` for internal work assignment/notification.
- Current source boundaries in `src/ai_group_platform/incidents.py`, `src/ai_group_platform/incident_workflow.py` and `src/group_operating_systems/tasks/sla_dead_letter_governance.py`.

The inspected incident and notification components are local reference capabilities. They do not prove independent production durability, external alert delivery, a paging provider, an on-call rota or production operational readiness.

## 2. D01 disposition

**ACCEPT-WITH-CONDITIONS** the operational handling objectives in D02-W1-EC12-001 §§2.6–2.8, 3.2–3.3, 4 and F-01/F-02 of §6, subject to the controls below.

This disposition is limited to D01's operational workflow and runbook remit. It does not approve a runtime schema/API, implementation, provider, infrastructure, permission, retention policy, or production activation. It does not satisfy D04, Architecture/Security or AD-040 review.

## 3. Required operational workflow

### 3.1 F-01 — provider mutation may have succeeded; terminal audit acknowledgement is failed or unknown

1. Preserve the original `operation_id`, event identity, secret reference (minimized), exact Business/resource scope, action, source boundary and timestamps. Do not generate a replacement identity to make the case appear new.
2. Classify the outcome as **UNKNOWN** whenever the provider effect or terminal audit commit cannot be established. Do not relabel it as failed, rolled back or successful.
3. Quarantine/suspend further mutation for that logical operation. Do not automatically retry write, activation or retirement; do not create a second mutation or a new operation identity.
4. Use a read-only provider status/idempotency lookup with the same operation identity, if and only if a future provider contract proves that lookup is authoritative and the operator is freshly authorized for the exact scope.
5. Resolve only when evidence establishes one of the following: (a) the mutation did not take effect and a governed same-identity retry is safe; or (b) the mutation took effect and the exact terminal audit evidence is durably confirmed. Otherwise retain UNKNOWN and escalate.
6. Record the resolution evidence, executor, independent evidence reviewer, timestamps and any residual uncertainty in the incident timeline. Do not close an incident solely because a timeout elapsed or a local retry returned success.

No provider status guarantee or safe retry capability is established by this review. Until those capabilities are designed, implemented and independently tested, the only accepted response to ambiguity is hold/quarantine plus status investigation and escalation; blind mutation retry is prohibited.

### 3.2 F-02 — authorization denied; denial-event append fails

1. Preserve the original denial. A logging failure must never convert the denial into an allow, retry the protected action, or replace the denial result with an audit-sink exception.
2. Raise a separate operational exception/alert containing only bounded metadata: source/authorization boundary, principal reference, exact scope reference, action, stable operation/event identity where available, timestamp and normalized append-failure code.
3. Do not include secret bytes, credentials, tokens, retrieved material, secret-bearing request bodies, provider response bodies or raw exception text.
4. If the exception/alert channel is unavailable or its acknowledgement is unknown, retain the denial and escalate the channel failure as a separate UNKNOWN operational condition. Do not claim that an alert was delivered merely because a local incident/notification row was written.
5. Do not fabricate a SecretAccessAuditEvent for a denial made before SecretAccessService. The source that made the decision remains authoritative.

### 3.3 Incident, assignment and evidence ownership

- Reuse the existing Platform Incident Registry as the incident-lifecycle system of record where its authorized, exact-Business interface is available. Reuse the existing internal notification/work-assignment capability for internal coordination where authorized. Keep outbox delivery state in its existing source store.
- Do not create a parallel Group-wide exception queue or move incident, notification, outbox, Secret audit and witness records into a duplicate store.
- A local incident or internal notification record is not an external alert receipt and is not proof of independent durability. The production exception/alert channel must be separately designed and its failure domain, acknowledgement and escalation path reviewed by Architecture/Security and independently assured by AD-040.
- Keep the roles distinct: incident coordinator; authorized executor; evidence custodian/submitter; independent reviewer; and Owner decision-maker for reserved matters. The executor must not independently certify their own remediation.
- Revalidate identity and exact Business scope at each inspection or mutation. This review grants no permission and does not authorize replay, restore, credential access or privilege changes.

## 4. Escalation and runbook requirements

The future operational runbook must define, without inventing numeric thresholds in this decision:

- how F-01/F-02 exceptions are opened or linked to the existing incident record;
- the service/Business owner and operational escalation contact;
- the distinct executor and evidence reviewer;
- the exact status evidence needed to resolve UNKNOWN;
- how failure of the exception/alert channel itself is handled;
- what remains quarantined while status or audit evidence is unresolved;
- how denial preservation is verified;
- how an incident is resolved/closed with a reason and evidence references.

Use an already approved severity/priority policy if one applies. This decision sets no severity mapping, paging threshold, response-time target, retry count, retention value, RTO or RPO. If no approved severity or escalation rule covers this case, record the gap and seek the required policy decision rather than inventing a threshold.

## 5. Conditions and owners

| Condition | Required evidence | Accountable owner / review |
|---|---|---|
| C1. Exception channel is distinct from the failed Secret audit append boundary | Architecture and Security identify the actual write/ack/failure domains; AD-040 independently challenges independence and evidence sufficiency | Architecture/Security; AD-040 |
| C2. F-01 status resolution is safe and idempotent | Provider-neutral status/idempotency contract and fault tests proving no blind mutation retry or false terminal result | D02; Architecture/Security; AD-040 |
| C3. F-02 denial remains preserved when alert append fails | Fault test proves denial remains denial; independent exception path and its own unavailable/unknown behavior are evidenced | D02; D01; Architecture/Security; AD-040 |
| C4. Incident and notification records remain correctly scoped and non-duplicated | Reuse existing incident/outbox/notification systems of record; exact-scope authorization and role separation evidence | D01; Architecture/Security |
| C5. Operational lifecycle and records handling are acceptable | Classification, access/history, retention/legal-hold/deletion dependencies reviewed without values being presumed | D04; D05 as applicable |
| C6. Runbook and operational exercise are complete before activation | Named service ownership, escalation route, exercised UNKNOWN/denial-failure scenarios and independent evidence review | D01; AD-040; Owner for reserved activation |

## 6. Open items and non-decisions

Still unresolved: production incident/alert delivery, named on-call ownership, independent exception-channel failure domain, provider status/idempotency guarantees, status-resolution authorization, severity mapping, numeric service levels, records lifecycle, retention/legal hold/deletion, durable provider/anchor, credentials/key custody, permissions, deployment and production activation.

This D01 disposition does **not**:

- accept the entire D02 contract on behalf of D04, Architecture/Security or AD-040;
- certify an independent durable exception channel or production alerting;
- select a provider, topology, infrastructure or paid service;
- grant any new permission or credential;
- set severity, paging, retry, retention, RTO or RPO values;
- authorize runtime implementation, replay, restore, deployment or production launch.

**Gate:** D01's operational review is recorded as ACCEPT-WITH-CONDITIONS. The cross-department contract remains under review until D04, Architecture/Security and AD-040 findings are recorded and reconciled. Runtime implementation remains gated.
