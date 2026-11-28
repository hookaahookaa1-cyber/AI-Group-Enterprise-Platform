# D02 Technology & AI Systems — Reference Operating System Design

## Service register
- Record service owner, criticality, data classification, dependencies, runbook and RTO/RPO.
- Service activation requires explicit Owner approval.

## Change management
- Change request includes risk, impact, rollback plan, test evidence and security review.
- Independent review precedes Owner approval.
- Implementation and verification are separate evidence-recording steps; the service does not execute deployment or infrastructure changes.

## Release management
- Record artifact SHA-256 digest, source commit, version, environment, test evidence and security scan.
- Independent release review and Owner approval precede deployment evidence recording.
- Deployment is never invoked by this service; external evidence must prove that it occurred.
- Independent post-deployment verification is required before release is Verified.

## Incident response
- Record severity, impact, timeline, mitigation, recovery and postmortem evidence.
- Closure requires verified recovery and postmortem. No pager or external incident provider is connected.

## Backup and recovery
- Store backup object reference, content hash, encryption evidence, secret alias, retention deadline and restore-test reference.
- Never store key material. A backup is not considered restore-tested until separate restore evidence is verified.
- No backup/restore provider is connected or invoked.

## Security findings
- Findings require source evidence and remediation plan.
- Remediation and verification actors must be different.
- Unresolved risk acceptance requires explicit Owner evidence.

## SLO reporting
- Store evidence-backed availability, p95 latency and error rate snapshots with reporting period.
- Metrics are not fabricated and do not imply an operational monitoring feed exists.

## Deferred integrations
Cloud runtime, CI/CD, monitoring/APM, backup/object storage, key management, vulnerability scanning, incident paging, asset inventory and cost/quota telemetry remain unconnected. Production credentials, deployments, cloud resources and paid services remain separately approved.

## Prepared final-batch acceptance
Service activation; change review/Owner approval/implementation/verification; release digest/test/security/review/approval/deployment evidence; incident mitigation/recovery/postmortem; backup encryption/restore; independent security remediation; risk acceptance; SLO source evidence; and exact-scope reads. Tests are prepared but not run until the single final enterprise batch.


## Jurisdiction, hosting and data-location boundaries
Technology records describe technical services, assets, environments, providers, data classifications, backup locations and operational dependencies. These facts must not be treated as legal jurisdiction determinations by themselves.

- Record data residency/storage region, provider's legal domicile, service execution region, data-subject/employee location, and contractual governing law as separate attributes when the relevant integration is designed.
- A foreign cloud region, vendor domicile, CDN edge, backup location, telemetry destination or software dependency does not by itself replace the Group's Egypt default or prove a cross-border legal activity.
- If a technology change or service arrangement itself creates an evidenced activity involving Egypt and another country, capture an explicit activity-level jurisdiction context and route it through the shared legal review/Owner approval lifecycle.
- Do not infer tax, privacy, transfer, localization or regulatory obligations from infrastructure geography. Require current authoritative evidence, applicability review and qualified legal assessment.
- No production hosting region, provider, data residency setting or cross-border transfer is selected or activated by this design.
