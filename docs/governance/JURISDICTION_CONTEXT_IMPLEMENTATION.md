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


## D05/D06 integration status

- Legal contracts and compliance obligations now carry an activity jurisdiction context. If omitted, the context defaults to EG.
- A contract/obligation jurisdiction outside EG is rejected unless the activity explicitly lists it in a cross-border context.
- Contract approval and obligation activation require the cross-border context to be determined; pending review blocks the transition.
- Tax evidence carries the same context, defaults to EG, and rejects a rule jurisdiction outside the activity's declared countries.
- Tax evidence activation is blocked while a cross-border determination is pending.
- The registered legal entity's actual jurisdiction remains a verified registry fact and is not overwritten by the Group default.
- The tax/legal tests are added to the existing combined acceptance runner; no tests were run during this incremental work.
