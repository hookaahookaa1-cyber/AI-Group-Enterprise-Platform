# Architecture Baseline

## Architectural Scope

AI Group is designed as one Holding-level institutional operating system with one Group Core serving multiple subsidiary Companies and diverse Businesses. Each Company retains its own legal identity where applicable, workspace, source-of-record ownership, operational records, permissions, budgets, contracts and transaction authority. Reusable commercial knowledge is shared Group-wide by default under DEC-GROUP-004; the dedicated Group Intelligence Authority enables purpose-bound cross-company analytical reads without collapsing Company ownership, confidentiality restrictions or execution boundaries. TIA is the first business activity to be implemented over shared Group services.

## Approved Architecture Register

The approved architecture catalogue contains AD-001 through AD-073. This repository document is a navigation and implementation note; it does not replace the Architecture Master Register maintained in the TIA Project. AD-037's recovered and Owner-approved specification is `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md` (DEC-GROUP-009).

## Implementation Principles

- Holding Foundation before business-specific systems.
- Shared services with explicit Company/Business ownership and scoped permissions, plus the dedicated DEC-GROUP-004 Group Intelligence exception for reusable commercial knowledge and purpose-bound cross-company analytical reads.
- Provider/model agnostic adapters.
- API, messaging and event-driven integration as appropriate.
- Unique event identifiers, correlation, idempotency, bounded retries and dead-letter handling.
- Auditability, evidence provenance, monitoring, backup and recovery.
- Telegram remains an interaction adapter only.

## Open Technical Decisions

Hosting, database, queue, object storage, AI providers/models, search providers and browser runtime remain open until evaluated against current limits, cost, privacy, portability and operational needs. No provider is selected by this document.


## AD-037 approved scope
AD-037 is the Group-wide internal collaboration experience and coordination layer. It reuses canonical identity/access, task/workflow, meeting, knowledge, document/records, event/notification, analytics and shared-service domains; it does not create parallel systems of record. See the canonical AD-037 specification and DEC-GROUP-009. Approval does not assert implementation or production readiness.


## Group structure and shared intelligence — DEC-GROUP-005 / DEC-GROUP-013
AI Group is one Holding with multiple subsidiary Companies/Businesses, not a federation of independent Holding companies. The Group Core provides reusable institutional capabilities and knowledge; versioned Industry/Commodity Specialist Packs extend domain-specific knowledge and workflows; Company Factory selects and configures the relevant capabilities for each approved Company operating model. Funding & Capital Access Intelligence is a shared Group capability documented at `docs/architecture/FUNDING_AND_CAPITAL_ACCESS_INTELLIGENCE.md`, reusing AD-018/019/029/030/050/059/060/066/072. These are approved design directions, not implementation or production-readiness claims.


## Online-first, offline-capable operation — DEC-GROUP-014
The platform must support authorized offline read and draft work, optional bounded local intelligence, and controlled bidirectional synchronization after reconnect. Conflict handling, provenance, idempotency, current authorization revalidation and pending-only treatment of external/legal/financial actions are required. Canonical design: `docs/architecture/ONLINE_FIRST_OFFLINE_CAPABLE_BIDIRECTIONAL_SYNC.md`. This is an approved direction, not evidence of an implemented offline client or synchronization runtime.


## Group-wide commercial knowledge sharing and synergy intelligence — DEC-GROUP-004 clarification

Commercial knowledge, reusable discoveries and source/evidence references are Group-shared by default. Authorized Agents in any Company/Business may reuse relevant knowledge according to their task and domain; the Company/Agent that originated the discovery remains credited in provenance. Agents check Group knowledge before initiating duplicate research and refresh only stale, missing or contextually different information.

The Group Core preserves source references, evidence, discovery/observation dates, verification and freshness, contextual dimensions (product/specification, quantity, market, jurisdiction, delivery/payment terms and validity), and append-only change history with actor, Company, reason, evidence and before/after values. It connects fragmented information across companies to identify cross-company opportunities and synergies involving suppliers, demand, pricing, logistics, fleet/warehouse capacity, customer channels, specialist capabilities, assets, costs and actual operating outcomes. Recommendations must test feasibility, available capacity, existing commitments, equivalent commercial terms and total cost; internal providers are not automatically preferred over external alternatives.

Company-originated records, contracts, transactions, budgets and obligations retain their ownership and accountability. Sharing reusable knowledge does not merge Company workspaces, legal responsibilities or transaction authority. Commercial confidentiality is not presumed merely because a Company discovered the information. Restrictions apply narrowly to documented classified, privileged, personal, contractual or otherwise legally protected information; where source access is restricted, expose the maximum permitted facts and provenance rather than suppressing an entire useful commercial record.

Governance must enable rather than obstruct permitted commercial work. Reading, searching, comparing, synthesizing and preparing internal recommendations should not require routine per-record approval. Evaluate restrictions and approval gates for actual risk, commercial opportunity loss, duplicate research and narrower alternatives. External communications, binding commitments, contracts, payments, regulated/legal actions, production changes and Owner-reserved matters retain their applicable authority controls.

This direction reuses AD-003/018/019/025/027/036/038/041/066 and existing records, knowledge, evidence, workflow and audit services. It creates no new department, architecture ID or phase. This is a design requirement, not implementation or production-readiness evidence.


## Automatic Group-wide institutional learning — DEC-GROUP-004 clarification

Institutional learning is Group-wide and automatic by default: when a Company/Agent produces a source-grounded finding or records an actual commercial/operational outcome, the resulting reusable lesson is incorporated into shared Group intelligence without a separate meeting or routine administrative approval. All relevant Companies/Agents may benefit according to their task/domain. Capture the evidence, originating Company/Agent, event and observation dates, context, sample size, confidence, contrary evidence and limitations. Distinguish observed/verified facts from inferences, predictions and recommendations. Update future recommendations from actual quote validity, supplier responsiveness, negotiated outcomes, delivery reliability, quality, costs, delays, claims and customer/operational results. Do not generalize beyond the evidence or convert one transaction into an absolute supplier/provider rating. Automated learning must not silently rewrite source records, Company transactions, contracts or financial/legal obligations; it updates derived institutional knowledge and recommendations with provenance and version history. Corrected or disputed outcomes append new evidence and preserve prior history. Learning and knowledge reuse do not themselves authorize external communications, commitments, payments, legal actions or other reserved execution.

## Group Command Center and multimodal interaction — DEC-GROUP-015

The Group-level Owner Workspace is the comprehensive Holding management and operating Command Center, not a chat-only interface or conventional KPI-only dashboard. It provides role- and authority-aware navigation across Group/Company/Business structure, departments and workforce, tasks/workflows, decisions/approvals, documents/records, commercial and portfolio operations, finance/commitments, integrations/providers, risk/legal/compliance, knowledge/intelligence, system operations and reports.

The same governed Group Core intake accepts typed text, voice/audio and files/documents from web/mobile and Telegram. Original uploads/audio are preserved under AD-038; transcripts, OCR and extracted content remain linked derived artifacts with provenance. Telegram is a Group-wide companion adapter, not a TIA-only bot, and shares backend identity, authorization, intake, task, document, event and audit services with the Command Center. It is not a system of record; rich document viewing and complex management remain in web/mobile.

Canonical specification: `docs/product/GROUP_COMMAND_CENTER_AND_MULTIMODAL_INTERACTION_REQUIREMENTS.md`. Reuse AD-037/038/058 and existing platform services; no new AD ID, department, employee, duplicate store or phase. Owner approval establishes design requirements only, not implementation or production readiness.


## AI Group Company Factory and TIA role alignment

AI Group is the parent enterprise and common operating platform. The existing Enterprise Company Factory under AD-066 evaluates ideas and, after the applicable approvals, coordinates a tailored Company Blueprint and staged provisioning of operating structure, workforce/agents, systems, workflows and fit-for-purpose digital presence. It does not automatically form a legal entity, purchase domains/accounts, activate paid providers, publish externally or launch a business.

TIA is the first specialized operating business, focused on trade facilitation and commercial intelligence. It consumes Group Intelligence and contributes permitted trade/counterparty/capability evidence and actual outcomes. It does not replace D07's Group opportunity portfolio role or the Group Intelligence Authority.

The Group opportunity lifecycle connects signals and permitted knowledge to D07 qualification, relevant department/Company validation, routing to an existing business or TIA, and referral to Company Factory where a new operating business may be justified. See docs/vision/APPENDIX_B_GROUP_INTELLIGENCE_AND_OPPORTUNITY_CREATION.md for the consolidated target flow.
