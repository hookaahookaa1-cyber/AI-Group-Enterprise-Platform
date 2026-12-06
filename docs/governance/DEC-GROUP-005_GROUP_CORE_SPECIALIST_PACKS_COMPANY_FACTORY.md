# Group Core, Industry Specialist Packs & Company Factory Configuration

**Decision ID:** DEC-GROUP-005  
**Status:** APPROVED — Owner direction  
**Approval basis:** Explicit Owner approval in the TIA project conversation, 6 December 2026  
**Scope:** AI Group shared capabilities, knowledge/intelligence, product/sector models and all current/future Group companies  
**Related architectures:** AD-018, AD-023, AD-024, AD-025, AD-026, AD-027, AD-028, AD-056, AD-057, AD-066  
**Related decisions:** DEC-GROUP-001, DEC-GROUP-002, DEC-TIA-001, DEC-VENTURE-003, DEC-VENTURE-004

## 1. Decision

AI Group shall maintain a comprehensive, reusable capability and knowledge universe at Group level while configuring each Company dynamically according to its approved business model, market, operating responsibilities, assets, resources, obligations, risk and stage.

The architecture is divided into three complementary layers:

1. **Group Core:** generic reusable commercial and operational engines and shared semantics.
2. **Industry / Commodity Specialist Packs:** versioned, scoped domain knowledge, specifications, protocols, evidence requirements and specialist workflows.
3. **Company Factory configuration:** selects and configures the relevant core capabilities and specialist packs for each Company's actual operating model. Selection does not itself authorize activation or external action.

## 2. Group Core responsibilities

Group Core shall provide reusable foundations where semantics are genuinely common across sectors, including product and specification references, market/opportunity intelligence, counterparty and role concepts, sourcing/procurement, requests and offers, contract and obligation references, quality/evidence/inspection concepts, inventory/availability semantics, logistics and delivery concepts, provenance/verification, commercial analysis and workflow/decision controls.

The core must preserve generic meanings and must not embed a sector's unique convention as if it were universal.

## 3. Specialist Pack responsibilities

Specialist packs may cover petroleum/refined products, precious metals, base/industrial metals, agriculture, chemicals and other sectors as justified. Packs may provide sector-specific classifications, grades/specifications, units/conversions, sampling/testing and inspection procedures, market conventions, document requirements, custody/chain-of-custody practices, delivery considerations and regulatory/compliance references.

Each rule or protocol must be classified accurately as a standard, industry practice, contract term, regulatory requirement, provider procedure or internal policy. It must be sourced, scoped, versioned, effective-dated and carry a verification state. Jurisdiction, product, market, transaction parties and provider applicability must be explicit where relevant. No single generic protocol is presumed universal.

Specialist packs extend core contracts through versioned/namespaced extension points. They must not silently redefine core ownership, custody, quantity, availability, authority, evidence or authorization semantics.

## 4. Company Factory configuration

Company Factory shall assess and select capabilities/packs based on the Company's actual operating model and lifecycle. Examples include intermediary/broker, marketing/agency, principal trader, service provider, logistics provider, distributor or manufacturer. The selected configuration must reflect who owns goods, who is seller of record, who holds custody, who stores/handles/transports goods, who contracts/pays providers, and which delivery/cost/liability obligations the Company actually undertakes.

A Company may begin with a lean model (for example marketing, brokerage or agency for third-party products without inventory or logistics obligations) and later expand to principal trading, storage, logistics, distribution or manufacturing through governed configuration changes. Do not invent inventory, warehouses, transport, costs, roles, workflows, integrations or readiness where the Company's model does not require them.

Capability states remain: Selected/Required, Not Applicable (with rationale), Deferred, and Unknown/To Be Validated. The Group catalogue's completeness does not imply that every Company selects or activates every capability.

## 5. Architecture and ownership alignment

Use existing architecture homes; do not create a new department, architecture ID, duplicate system of record or implementation phase:

- AD-018: sourced knowledge, intelligence, rules and strategic decision support.
- AD-023: product/service portfolio, classifications and specifications.
- AD-024/025/026/027/028: sourcing, inventory/assets, manufacturing/quality, logistics and international trade.
- AD-056/057: regulatory/certification and traceability/provenance/chain of custody.
- AD-066: Company Factory selection, configuration and lifecycle orchestration.

D07 coordinates Group-wide opportunity intelligence and strategic portfolio implications; D03 contributes research and domain intelligence; D04 supports knowledge lifecycle and learning; D05 assesses legal/regulatory/contractual interpretation; D01 defines operational implications; D02 governs technical contracts, data, integration and controls; Finance and other relevant functions contribute within their remit. This decision does not create new organizational roles or permissions.

## 6. Governance requirements

Every specialist rule/profile must carry, as applicable: stable identifier, namespace, version, source/issuer, source reference, product/category scope, jurisdiction/market/provider/party scope, publication/effective/expiry dates, verification state, supersession link, owner/steward and change history. Conflicts must remain visible and be escalated for assessment; the system must not silently select a preferred rule without a defined policy.

Company selection is a design/configuration decision; activation, spending, legal commitments, provider engagement, external communications, stock allocation, sale, delivery commitments, production deployment and other controlled actions remain subject to their existing approvals and exact-scope authorization.

## 7. Non-goals and constraints

This decision does not:
- authorize production schema/API/runtime implementation or migrations;
- select or connect external providers, standards databases or paid services;
- authorize credentials, permissions, procurement, spending or data transfer;
- authorize legal formation, commercial contracts, external offers or commitments;
- create a new department, architecture ID (including AD-074), implementation phase or prerequisite;
- change W0-W7 sequencing, W1 blocking status, TIA production integration after W7, or any production gate;
- assert that any specialist pack, protocol catalogue or company configuration is already implemented or production-ready.

Implementation remains dependency- and evidence-controlled through the existing plans and gates.

## 8. Acceptance expectations

Before implementation acceptance, demonstrate that:
1. generic core workflows operate without requiring a sector-specific pack where no such specialization is needed;
2. specialist extensions are versioned, namespaced, scoped and compatible with the core contract;
3. standards, practices, contract terms, regulations, provider procedures and internal policies remain distinguishable;
4. effective dates, source provenance, verification state and supersession are preserved;
5. missing, conflicting, stale or incompatible specialist knowledge remains UNKNOWN/CONFLICTING/STALE rather than guessed;
6. Company Factory selects only capabilities relevant to the Company's approved operating model and records Not Applicable/Deferred/Unknown states with rationale;
7. no selected capability implies an unapproved permission, external action, legal obligation or production activation.

**Current status:** DEC-GROUP-005 is an approved architectural/governance direction. Detailed implementation contracts, source catalogues, Company configurations and runtime behavior remain to be designed, tested and separately accepted under existing gates.
