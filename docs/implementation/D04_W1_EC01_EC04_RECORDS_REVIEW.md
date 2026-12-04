# D04-W1-EC01-EC04-001 — Bounded Records & Knowledge Review

**Date:** 2026-12-04  
**Department:** D04 Learning, Development & Knowledge Management  
**Authority:** DEC-AUTH-001 delegated D04 decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — records/provenance objectives only

## 1. Scope

This review covers records, provenance, knowledge integrity and minimization objectives for EC-01 through EC-04. It does not approve sensitivity tiers, retention periods, legal hold, deletion, historical-read permissions, export, storage/provider selection or production activation. EC-05–EC-11 are covered separately by D04-W1-EC05-EC11-001; EC-12 by D04-W1-EC12-001.

## 2. Common records principles

- Preserve stable source IDs, action, actor provenance, exact scope, outcome, timestamp and correlation where justified.
- Keep identity/session, permission/authorization, approval/decision and policy/configuration evidence distinct.
- Preserve versions, supersession and append-only history where source models require it.
- Do not copy passwords, tokens, session secrets, credentials, private keys, raw approval evidence bytes or unnecessary personal/commercial content into audit metadata.
- Incomplete producer mapping or historical enumeration remains UNKNOWN / NOT_PROVABLE.
- Historical retrieval must be governed and attributable; this review grants no read permission.

## 3. Class-specific records observations and conditions

### EC-01 — Identity, Authentication & Session
- Preserve authentication outcome, workforce/workload identity, session lifecycle and external identity binding/state as distinct but correlatable records.
- Keep session IDs and principal/employee/worker IDs as identifiers; never record raw credentials, bearer tokens, session secrets, CSRF values or private key material.
- Preserve identity lifecycle and permission-grant revocation as separate events; 'access.revoke.identity_lifecycle' remains EC-02.
- Record the provenance of the source that made the authentication/identity decision; do not fabricate SecretAccessAuditEvent for a pre-service denial.

### EC-02 — Access, Permission & Authority Changes
- Preserve grant/revoke, role-permission mapping, authority-rule lifecycle and authorization allow/deny/not-found outcomes as separate actions.
- Keep target permission, role, actor and exact scope references; do not duplicate credential/token/session material.
- Owner-reserved controls and their approval references must remain attributable; approval request/ApprovalRecord is EC-03, not an EC-02 authorization event.
- Incomplete or non-transactional source mappings remain explicit; do not infer complete access history from a filtered audit query.

### EC-03 — Approval, Decision & Reserved Authority
- Keep ApprovalRequest, ApprovalRecord, DecisionRecord, provider-usage-overrun artifact, catalog approval case/event stream and Company Factory Owner-decision preparation artifact as distinct records.
- Preserve requester, preparer, reviewer, CEO, Department Director and Owner identity and exact approval-stage provenance.
- Catalog case/event records and Foundation AuditEvent mirrors are distinct evidence; correlate without merging or double-counting.
- Preserve exact case/package fingerprint, scope, version and evidence references; do not copy full approval evidence bytes or confidential package payloads into audit metadata.
- Rejected final approval remains request-transition evidence where no ApprovalRecord is created.

### EC-04 — Policy, Governance & Control Configuration
- Preserve PolicyRecord IDs/versions, permission catalogue lifecycle and immutable SoD policy versions separately.
- Preserve draft/active/inactive/retired transitions, supersession and exact Owner approval references.
- The latest SoD version is authoritative; a latest DRAFT or RETIRED version blocks fallback to an older APPROVED version.
- Catalog approval cases are EC-03, not EC-04 policy configuration.
- Do not infer legal policy retention or deletion requirements from the existence of versioned tables.

## 4. Records lifecycle and governance gaps

Still open and requiring separate D04/D05/Legal/Owner decisions:
- sensitivity classification and named record ownership;
- retention duration and enforcement;
- legal hold and preservation triggers;
- deletion, correction, supersession and archival rules;
- historical-read and export permissions;
- records access review and audit-history completeness.

No values or permissions are inferred by this review.

## 5. Non-authorization

This review does not authorize retention duration, legal hold, deletion, export, historical-read permission, credentials/key custody, new permission, provider/storage selection, schema/API change, deployment or production activation.

## 6. Conclusion

D04 accepts records/provenance and minimization objectives for EC-01 through EC-04 with conditions only. Complete producer mapping, field-level minimization tests, records lifecycle and governed historical access remain open. This is not records-lifecycle approval or AD-040 assurance.
