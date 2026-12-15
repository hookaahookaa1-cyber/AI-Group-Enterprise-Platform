# D05-W1-FND062-003 — TIA product-requirement update audit action

**Decision date:** 2026-12-15  
**Authority:** Owner approval recorded in issue #1575; bounded EC-08 policy disposition  
**Status:** APPROVE-WITH-CONDITIONS — exact future action policy classification only  
**Related decisions:** D05-W1-EC08-001; D05-W1-FND062-001; D05-W1-FND062-002  
**Canonical approval record:** https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/1575

## 1. Exact disposition

Classify only the exact audit action:

- **Audit action:** `tia.request.requirements.update`
- **Class:** EC-08 — TIA Commercial Process & Tool Activity
- **Disposition:** FOUNDATION_ONLY
- **Resource type:** `trade_request`
- **Resource ID:** exact TradeRequest ID
- **Actor:** authenticated Foundation employee principal derived from the trusted request context
- **Scope:** exact authoritative Business tuple (`group_id`, `company_id`, `business_id`), represented by the Business-scoped audit key
- **Outcome/version metadata:** operation outcome and expected/new request version only where the accepted audit envelope supports them

This is an exact-value disposition. No wildcard, prefix rule, or other action value is approved.

## 2. Separate permission namespace

The proposed permission identifier is also the literal `tia.request.requirements.update`. Its identical spelling does not make it the audit action: permission evaluation and audit classification are separate controls.

This decision does **not**:
- create or seed an active permission-catalogue entry;
- create a role mapping or individual grant;
- grant the permission to any employee, role, workload or Business;
- prove an active catalogue snapshot or production authorization path.

Any eventual permission registration/grant must use the authoritative catalogue and Owner-governed grant workflow, with exact Business scope and no automatic grant.

## 3. Mutation and minimization boundary

The future operation is limited to validated product-requirement fields on one TradeRequest. It is not a lifecycle/status transition and must not reuse `tia.request.transition`.

The future update contract requires:
- mandatory `expected_version`; stale versions fail closed without mutation;
- immutable next TradeRequest version; prior versions remain available;
- a non-empty reason or evidence reference when changing a populated value;
- a separately retained, governed provenance record for the reason/evidence reference.

The Foundation audit event must remain minimized to operation/resource/scope/actor/version/outcome fields supported by the accepted event contract. Do not copy product payloads, buyer/supplier data, reason text, evidence bytes, secrets or credentials into the audit event.

## 4. Activation gate

This decision classifies a future exact action only. At this decision baseline, it does not establish a source callsite that emits this action, a TIA API mutation route, a durable request write, an accepted append acknowledgement, or a proven transaction boundary.

Write activation remains disabled until:
1. the durable Foundation append, typed acknowledgement/read-back, transaction/UoW and recovery contract is accepted under #521 (or a separately Owner-approved safe transaction/outbox contract is accepted);
2. the reason/evidence provenance has a separately approved durable retention path;
3. the exact source producer, authenticated actor, authoritative Business tuple, optimistic concurrency and append-failure behavior are tested against that accepted contract;
4. the applicable D02, D04 and Architecture/Security conditions are satisfied.

UNKNOWN/QUARANTINED outcomes remain fail-closed. No blind retry, automatic replay, reconciliation release or substitution of event identity is authorized.

## 5. Explicit exclusions

This disposition does not authorize:
- an API write route or production runtime composition;
- schema or live database migrations;
- automatic permission grants or permission widening;
- Foundation-to-Group-Tool witness mapping or a new independent failure domain;
- external supplier/buyer contact, RFQ dispatch, quote requests or commercial commitments;
- provider activation, credentials, paid usage, deployment or production activation;
- payment, contract, offer acceptance or other binding commercial action.

**Gate status:** #521 remains OPEN / BLOCKING W2. W1 remains NOT ACCEPTED. This exact policy disposition is not producer conformance, transaction acceptance, W1 acceptance or production readiness.
