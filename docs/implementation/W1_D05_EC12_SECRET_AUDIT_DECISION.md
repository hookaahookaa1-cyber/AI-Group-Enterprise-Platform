# D05 Decision Record — W1-EC-12 Secret Access & Credential Material Audit

**Decision ID:** D05-W1-EC12-001  
**Date:** 2026-12-04  
**Authority:** Owner-delegated interim D05 decision authority under DEC-AUTH-001; departmental responsibility allocation DEC-W1-001  
**Status:** D05 disposition recorded; technical implementation remains gated by D02, D01, D04, Architecture/Security and AD-040 review as applicable  
**Scope:** W1-EC-12 only. This record does not disposition the other eleven candidate classes.

## 1. Decision

**APPROVE W1-EC-12 as a standalone policy event class**, named **Secret Access & Credential Material Lifecycle Audit**. It is not nested inside the general access/permission-change class because secret-material operations have distinct confidentiality, minimization, failure and recovery requirements.

The class covers attributable attempts and outcomes for secret staging/write, activation, retrieval/read, version listing, retirement, authorization denial, not-found, provider failure and audit-evidence failure/uncertain outcome. The policy covers both successful and unsuccessful attempts, including denials occurring before the SecretAccessService boundary where an authoritative upstream source can record them.

## 2. Source-of-record and attribution rules

1. The source that makes an authorization decision is authoritative for that decision:
   - TIA-local gateway denials are recorded by the TIA gateway/application audit source.
   - Foundation authorization denials are recorded by the Foundation authorization/audit source.
   - Requests reaching SecretAccessService are recorded by the SecretAccessAuditEvent source.
2. Do not fabricate a SecretAccessAuditEvent for a request that never reached that service. Do not treat its absence as proof that no request occurred.
3. Preserve source identity and provenance. Where one logical attempt crosses sources, correlate records using a shared correlation/causation reference when available; do not merge distinct source records or double-count them as separate attempts.
4. Until source enumeration and cross-source mapping are demonstrably complete, coverage and absence conclusions remain **UNKNOWN / NOT_PROVABLE**.

## 3. Required outcome coverage

The technical contract must represent, at minimum:
- allowed/successful operation;
- denied authorization, including the denying boundary;
- secret or version not found;
- provider/storage failure;
- audit append failure;
- operation outcome uncertain (including cases where a mutation may have completed but durable audit acknowledgement was not confirmed).

The event contract must distinguish the operation outcome from the audit-recording outcome. A failed audit append must never be misreported as a denied secret operation or as proof that the operation did not occur.

## 4. Data minimization

Permitted minimum metadata, subject to D02 field mapping and D04 records review:
- stable actor/principal reference;
- secret alias/reference and business/resource scope, minimized to the least identifying value needed for accountability;
- action and authorization boundary;
- operation outcome and audit-append outcome;
- occurrence timestamp;
- stable event identity and stream/sequence identity;
- correlation/causation reference where available;
- version reference only when required to distinguish a lifecycle operation.

**Prohibited:** secret bytes, plaintext credentials, tokens, private keys, secret payloads, or copies of retrieved material. Error details must be normalized/redacted to prevent provider responses from leaking secret material.

## 5. Durability and witness policy

A durable, independently administered audit anchor is **mandatory before production use** of secret-material operations. An in-memory or same-boundary local database sink is not sufficient evidence of this control. This decision does not select a vendor, storage provider, account, key-management system or deployment topology.

The source event, Foundation audit record, Group Tool witness intent/receipt and recovery package remain distinct evidence objects. No automatic bridge or completeness across them is implied. AD-040 must independently assess the evidence chain and control operation.

## 6. Failure and enforcement policy

1. Secret-material operations must not be treated as production-eligible unless the mandatory audit path can provide durable acknowledgement under the approved technical design.
2. For a new sensitive operation, D02 must design fail-closed enforcement when required audit evidence cannot be durably committed.
3. If the operation may already have taken effect before an append/acknowledgement failure, classify the result as **UNKNOWN**, preserve an idempotency/status-resolution path, and prohibit blind automatic retry.
4. Denial must remain denial even if recording the denial fails; the implementation must preserve the access-denial result while raising an auditable operational exception/alert through an independently available channel. Do not fail open.
5. Exact transaction/outbox mechanics, retry limits, reconciliation API and exception workflow are D02/D01 design work, not specified as implementation by this policy decision.

## 7. Delegation and reserved decisions

This disposition is an exercise of the Owner's standing interim departmental-decision delegation recorded as DEC-AUTH-001. The decision is limited to D05's existing Legal & Governance mandate and the W1-EC-12 policy boundary.

This D05 disposition approves the policy boundary and control objectives for EC-12. It does not:
- approve a schema/API or runtime implementation;
- select a provider, paid service, infrastructure or production account;
- set a retention period, legal-hold duration or deletion schedule;
- grant permissions or approve production credentials/key custody;
- authorize replay, restore, deployment or production launch;
- supersede Owner/CEO reserved authority or applicable legal counsel.

Any numeric retention, legal hold, cross-border processing, material residual risk, provider/cost commitment or launch decision remains subject to the project's existing authority framework and the relevant D04, Architecture/Security and Owner/CEO approvals.

## 8. Required downstream work

- **D02:** produce a versioned SecretAccessAudit technical contract mapping this policy to source-specific events, stable identity/sequence, enumeration/completeness, operation-vs-audit outcomes, append semantics, idempotency and F-01–F-05 fault/conformance tests.
- **D01:** define acknowledgement, quarantine, incident escalation and UNKNOWN-outcome operational handling.
- **D04:** review retention, access, legal hold, deletion and records lifecycle constraints; no retention value is set here.
- **Architecture/Security:** review trust boundaries, independent durability and administration separation.
- **AD-040:** independently test design and evidence, separate from policy authors, implementers and operators.

**Disposition:** W1-EC-12 is no longer pending D05. The remaining implementation and production gates are explicitly not approved by this record.
