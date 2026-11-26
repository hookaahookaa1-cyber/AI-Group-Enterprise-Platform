# Requirements Traceability Matrix — Initial Baseline

**Purpose:** Translate approved source requirements into traceable implementation controls without altering source wording or inventing source requirement IDs.

## Identifier Convention

The keys below (TR-BASE-*) are internal repository trace keys only. They are not original requirement IDs from the source specifications. Any original REQ identifier is preserved exactly when present. The historical REQ-0001 product-specific request is subject to its latest approved project amendments; the cancelled 30 meq/kg condition must never be reinstated.

## Traceability

| Internal Trace Key | Source Requirement / Control | Source Location | Architecture Mapping | Phase | Initial Acceptance Evidence |
|---|---|---|---|---|---|
| TR-BASE-001 | Model the digital group for multiple companies and business activities; TIA is the first, not the only activity. | Implementation Blueprint §§1, 3.4; Architecture Register §§1–3 | AD-001, AD-002, AD-045, AD-073 | 1 | Create a test company and business; prove distinct IDs and scopes. |
| TR-BASE-002 | Build Holding Foundation before TIA business systems. | Implementation Blueprint §§2 and 13 | AD-001, AD-002, AD-045 | 1 | Phase sequence and dependency review; no TIA-first bypass. |
| TR-BASE-003 | Isolate company/business data and permissions while reusing shared services. | Implementation Blueprint §§2, 6; Architecture Register §6 | AD-003, AD-005, AD-036 | 1 | Cross-scope read/write tests deny unauthorized access. |
| TR-BASE-004 | Preserve Owner final authority and require explicit approval for reserved decisions. | Implementation Blueprint §5; Architecture Register §7 | AD-016, AD-017, AD-040 | 1 | Role/approval tests demonstrate reserved actions cannot proceed without approval. |
| TR-BASE-005 | Apply least privilege, RBAC/contextual controls and separation of duties. | Architecture Register §7; Implementation Blueprint §§4–5 | AD-005, AD-016, AD-033, AD-040 | 1 | Permission matrix and negative authorization tests. |
| TR-BASE-006 | Maintain decision, policy, approval and audit records with traceable history. | Implementation Blueprint §§3.1, 6; Architecture Register §§6–7 | AD-017, AD-038, AD-040 | 1 | Decision and audit records show actor, timestamp, scope and change history. |
| TR-BASE-007 | Separate Master, Reference, Transactional and Analytical data; assign data ownership and System of Record. | Implementation Blueprint §6; Architecture Register §6 | AD-003, AD-036, AD-038, AD-041 | 1–2 | Data dictionary records class, owner, steward, custodian and source of record. |
| TR-BASE-008 | Keep provider/model choices replaceable; store configuration and secrets outside source code. | Implementation Blueprint §§2, 8, 14 | AD-005, AD-006, AD-014, AD-034 | 2 | Secret scan and configuration tests; provider adapter contract test. |
| TR-BASE-009 | Do not incur paid service, subscription or billing commitments without Owner approval. | Implementation Blueprint §§2, 8, 14; project decisions | AD-015, AD-016, AD-017 | 2 | Cost-control test blocks unapproved paid provider activation. |
| TR-BASE-010 | Use Telegram only as an interaction/notification adapter, not as the system of record. | Implementation Blueprint §2; Master Project Spec §8 | AD-007, AD-008, AD-034 | 2–3 | Telegram outage does not destroy business records; commands are authenticated and audited. |
| TR-BASE-011 | Prevent lost or duplicated tasks/messages using idempotency, controlled retries and auditability. | Implementation Blueprint §§2, 7; Architecture Register §8 | AD-007, AD-009, AD-011, AD-013 | 2 | Replay/retry tests prove one logical outcome and retained task state. |
| TR-BASE-012 | Preserve evidence provenance, collection time, verification status and confidence for commercial facts. | Master Project Spec §§2, 9; Implementation Blueprint §6 | AD-003, AD-018, AD-036, AD-038 | 4–5 | Evidence record links fact to source, timestamps and verification state. |
| TR-BASE-013 | Respect website, platform and communication rules; do not bypass protections or send prohibited unsolicited messages. | Master Project Spec §§4.6, 10, 11 | AD-017, AD-028, AD-033, AD-039 | 5 | Outreach policy tests and approved-source/access controls. |
| TR-BASE-014 | Require explicit approval for binding financial/commercial/legal actions and initial outreach as specified. | Master Project Spec §11; Implementation Blueprint §§2, 5 | AD-017, AD-022, AD-029, AD-030 | 5 | Negative tests block send/accept/commit actions until valid approval exists. |
| TR-BASE-015 | Make workflow stages resumable after interruption without losing state or duplicating outreach. | Master Project Spec §5; Implementation Blueprint §§7, 16 | AD-009, AD-011, AD-013 | 2–6 | Fault-injection and recovery tests preserve state and prevent duplicate sends. |
| TR-BASE-016 | Test modules independently; retain test evidence; do not advance without phase acceptance. | Master Project Spec §15; Implementation Blueprint §§12, 13, 20 | AD-012, AD-012-A, AD-014 | All | Test run IDs, results, defects and approver recorded for each gate. |
| TR-BASE-017 | Design for mobile-first owner operations and controlled notifications. | Architecture Register §2; Implementation Blueprint §§3, 17 | AD-002, AD-007, AD-034 | 3, 6 | Owner can complete defined operational tasks on mobile; authorization tested. |
| TR-BASE-018 | Do not claim 24/7 continuity, recovery or readiness without tested controls and evidence. | Implementation Blueprint §§15–17; Architecture Register §9 | AD-011, AD-013, AD-064 | 2, 6–7 | Health, retry, backup/restore and recovery evidence; limitations documented. |

## Notes and Exclusions

- The matrix is an initial controlled extraction, not a claim that every requirement in every source has been captured.
- The complete detailed requirements baseline must continue to be reconciled against the organizational manual and TIA expanded business vision before Phase 0 is closed.
- Requirement priorities (P0–P4), detailed owners, and test case IDs are to be populated during controlled elaboration; they are not guessed here.
- The product-specific REQ-0001 content is not generalized into the Holding Foundation. Its current status and amendments must be respected when TIA requirements are elaborated.
- The architecture mapping is based on the Architecture Master Register and is not proof of implementation.
