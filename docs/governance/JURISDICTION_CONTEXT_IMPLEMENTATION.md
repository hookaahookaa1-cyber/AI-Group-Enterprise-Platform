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


## D04 knowledge and learning coverage

Knowledge records, learning modules and learning paths now carry the shared activity jurisdiction context and default to EG. Publication of knowledge and learning modules/paths is blocked while an explicit cross-border context remains pending review. Country-specific learning content therefore remains associated with the jurisdictions it actually addresses.
