# Jurisdiction Context Implementation Contract

The approved Group policy is implemented by `group_operating_systems.jurisdiction`.

## Runtime contract

- `ActivityJurisdictionContext.egypt_default()` yields `country_codes=("EG",)` when an activity has no explicit cross-border involvement.
- A foreign customer, supplier, currency or web source cannot silently change the default.
- Explicit cross-border context must include EG and at least one additional ISO alpha-2 country code, a connection type and evidence references.
- Cross-border context starts in `pending_review`. Any jurisdiction-sensitive legal/tax activation must call `require_determined()` and remain blocked until a qualified reviewer, determination reference and Owner approval evidence are present.
- A determined exception applies to that activity only. It does not alter the Group default.
- Currency, governing law, place of supply, entity registration, tax residency, tax rates and statutory obligations remain separate facts and are not inferred here.

## Boundary

This is a reusable domain primitive and test coverage. It is not yet injected into every D05/D06 or other department application-service record, does not load official Egyptian tax rules, and does not activate a legal entity. Follow-on integration must add the context to each activity record and enforce the gate at legal/tax decision and activation boundaries.


## D09 employment lifecycle coverage

HR onboarding and offboarding records now carry the shared activity jurisdiction context and default to EG. Owner approval of either lifecycle record is blocked while an explicitly cross-border employment context remains pending review. This preserves the Group default while allowing an evidence-backed country-specific employment exception.

## Remaining coverage boundary

The current activity-level integrations cover D02 technology service activation, D03 research project activation, D05 contract/obligation approval, D06 tax-rule activation, D07 opportunity advancement, D08 campaign/listing approval and D09 onboarding/offboarding approval. D01 generic task envelopes and some D04 knowledge/learning records do not yet carry jurisdiction context; add it only where a task or record has a genuine country-specific legal, tax, employment, privacy, regulatory or contractual exposure. Do not turn every internal task into a legal-jurisdiction decision.
