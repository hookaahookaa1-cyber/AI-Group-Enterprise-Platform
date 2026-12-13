# D05-W1-FND062-002 — TIA operational-analysis audit actions

**Decision date:** 2026-12-13  
**Department:** D05 Legal & Governance — delegated internal policy decision-surrogate  
**Authority:** DEC-AUTH-001/002 and DEC-W1-001; Owner's temporary departmental decision delegation  
**Status:** APPROVE-WITH-CONDITIONS — exact action policy disposition only  
**Baseline:** `main` at `85aac8bc9b87391f5d474cd70b22fa8e761f7215`  
**Related:** D05-W1-EC08-001; D05-W1-FND062-001; FND-062; Issue #521; TIA operational-analysis WP2

## 1. Decision

Classify only these two exact action values emitted by `TIAApplication._audit` under EC-08 TIA Commercial Process & Tool Activity and assign **FOUNDATION_ONLY**:

| Exact action | Exact source condition | Resource type | Operation |
|---|---|---|---|
| `tia.operational_analysis.run` | `OperationalAssessmentRun.reused is False` | `operational_assessment` | A new versioned operational-readiness assessment record is persisted. |
| `tia.operational_analysis.reuse` | `OperationalAssessmentRun.reused is True` | `operational_assessment` | The unchanged existing assessment is reused without creating a new assessment version. |

The decision adds only these two literal values. It does not approve a `tia.operational_analysis.*` wildcard or any other unlisted action.

## 2. Source evidence and rationale

Current source:
- `src/tia/application.py::TIAApplication.run_operational_assessment_as` authorizes with `tia.analysis.run`, calls the configured `OperationalAssessmentService.assess` inside the Foundation repository transaction, and emits one of the two exact audit actions using resource type `operational_assessment`, the returned assessment ID and the requested Business ID.
- `src/tia/application.py::_authorize_business` derives the exact Group/Company/Business scope from the registered Business and delegates to the Foundation scope authorization path. The actor returned by `_authorize` is the authenticated `context.principal.employee_id`.
- `src/tia/application.py::_audit` writes the exact action, actor, resource type/ID, `scope_key=business:{business_id}`, and `outcome=completed`; it does not add a free-form reason or assessment payload.
- `src/tia/analysis/operational_service.py::OperationalAssessmentService` reads the exact Business-scoped TradeRequest, validates inputs, derives module readiness using the local `OperationalAnalysisEngine`, persists a versioned `OperationalAssessmentRecord`, or returns the unchanged prior record when the module input fingerprint is unchanged. The service does not call a live search/browser provider, dispatch a communication, submit an RFQ, issue an offer, authorize spending, or perform a legal/regulatory filing.
- The operational-analysis API test demonstrates authenticated access, Business isolation, new assessment persistence, same-input reuse, and report inclusion. The accompanying exact-event assertions are added in the implementation PR for both action values.

The classification is based on the actual emitted event and operation, not on the authorization permission string. `tia.analysis.run` authorizes the request; it does not itself classify the different audit action names.

## 3. Boundaries

- These are internal TIA commercial-process/readiness events and remain in the Foundation audit path. No separate witness event is required by this exact D05 disposition.
- The record describes operational readiness only. It is not a tax calculation, customs decision, licensing determination, export/import clearance, shipping booking, financial approval, or supplier verification.
- An `incomplete` module result remains incomplete; missing inputs must not be fabricated or interpreted as a professional conclusion.
- Actor, exact Business scope, resource type and assessment ID must remain as observed.
- No event payload, raw input values, evidence bytes, credentials, secrets, or additional personal/commercial data may be added to the audit reason.
- D02 stable event identity, typed append/commit acknowledgement, exact read-back and restart/reconciliation remain open. D01 UNKNOWN handling and D04 records/minimization policy remain open. This policy decision does not promote the producer to CONFORMANT.

## 4. Effect on FND-062

D05-W1-FND062-001 classifies 22 exact TIAApplication helper action values. This decision adds these two exact operational-analysis values, bringing the bounded exact helper-action set to 24 values. Any other unlisted helper value remains UNKNOWN / NOT_PROVABLE. The shared FND-062 source row is not globally conformant merely because its exact policy subset is classified.

## 5. Non-authorization

This decision does not authorize external research providers, paid usage, legal or tax advice, licensing/certification conclusions, supplier outreach, RFQ dispatch, offer acceptance, contract commitment, payment, schema/API/permission changes, credentials, keys, retention/export changes, deployment, production activation, or phase acceptance.

**Disposition:** APPROVE-WITH-CONDITIONS for the two exact EC-08 action values only. D02/D01/D04/Architecture-Security and W1/#521 remain open.
