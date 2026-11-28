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


## Cross-department application

The shared context is also attached to the activity records that define jurisdictional exposure in:
- D02 Technology service records (data/service operating context), with service activation blocked while an explicit cross-border context is unresolved.
- D03 Research projects, with project activation blocked while an explicit cross-border context is unresolved.
- D07 Commercial opportunities, with opportunity-stage advancement blocked while an explicit cross-border context is unresolved.
- D08 Campaign plans and marketplace listings, with Owner approval blocked while an explicit cross-border context is unresolved.

These records default to EG when no cross-border context is supplied. A cross-border activity preserves EG and lists each additional country with connection type and evidence. The context is a jurisdictional workflow control, not a tax calculator or legal opinion.
