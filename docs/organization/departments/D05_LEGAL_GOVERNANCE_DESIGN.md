# D05 Legal & Governance — Reference Operating System Design

## Scope
The D05 reference system manages evidence-backed legal entity records, contract review/approval metadata, and compliance obligations. It is not a law practice, legal opinion engine, registry integration or signature service.

## Legal entity register
- Require exact Group/Company/Business scope, jurisdiction, legal name/form, registration number, tax-registration reference and official registry source.
- Create Draft records only.
- Apply Egypt (EG) as the Group default country context unless the activity explicitly records cross-border involvement; this does not assert that a legal entity is already registered in Egypt.
- Independent jurisdiction-qualified verification is required before Verified.
- Owner approval is required before Active.
- Egypt is the Owner-approved default country context. No legal entity, tax registration, tax rate or statutory obligation is seeded or assumed by default.

## Contract lifecycle
- Intake requires an Active legal entity in the same exact scope/jurisdiction and a verified counterparty.
- Preserve source document reference and clause/page evidence references.
- Preparer submits; independent qualified reviewer records review; Owner approval is a separate stage.
- Executed status is a record of external human execution only: trusted signed-document metadata and authorized signatory verification are required. The platform does not sign, send or bind a party.
- Original terms, source references and scope are immutable. Changes require a new version/record.

## Compliance obligations
- Require jurisdiction, active legal entity, competent authority, official source, publication/effective dates, due date and accountable employee.
- Draft -> independent qualified review -> Owner-approved Active -> evidence-backed Completed.
- Due-obligation read model is exact-scope and audited.
- Source freshness and legal changes require revalidation; no default jurisdictional obligations are loaded.

## Authority and safety
- Foundation permissions are checked at every application operation.
- Qualified reviewers are verified by jurisdiction and review type.
- Owner approval evidence is mandatory for entity/obligation activation and contract approval.
- No legal filing, registry submission, signature, contract acceptance or external legal commitment is performed.
- Confidential contract and entity records must remain within exact Business scope.

## Deferred integrations
Government registries, official legal databases, external counsel workflow, e-signature, document-content scanning, jurisdictional compliance calendars and production identity adapters remain unconnected. Their selection requires source/terms/privacy review and explicit authorization.

## Prepared final-batch acceptance
Entity verification and Owner activation; counterparty gate; independent contract review; Owner approval; signed-document/signatory evidence; official compliance source and due-date handling; obligation completion evidence; and exact Business isolation. The tests are prepared but deliberately not run until the single final enterprise batch.


## Group jurisdiction default enforcement

Legal contract and compliance-obligation records use the shared ActivityJurisdictionContext. The default is Egypt (EG). A foreign jurisdiction must be explicitly recorded as an activity-specific cross-border country with evidence. Contract approval and obligation activation remain blocked until the cross-border determination has independent review and Owner approval evidence. Actual legal-entity incorporation jurisdiction remains an independently verified fact.


## Egyptian legislation source baseline

Use `docs/governance/EGYPT_LEGAL_TAX_SOURCE_REGISTER_2026-11-28.md` as the official source inventory. It includes Companies Law 159/1981, Investment Law 72/2017, GAFI's 2026 procedural guide (translation only), and the official current legal-form service pages. The actual legal form must be chosen from verified ownership/activity facts and approved separately.
