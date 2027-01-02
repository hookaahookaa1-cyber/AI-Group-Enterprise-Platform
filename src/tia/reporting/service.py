"""TIA request-to-report aggregation with explicit provenance and open items."""

from __future__ import annotations

from uuid import uuid4

from tia.companies.models import normalize_legal_name
from tia.companies.repository import CounterpartyRepository
from tia.discovery.repository import DiscoveryRepository
from tia.evidence.repository import TIAEvidenceRepository
from tia.offers.repository import OfferRepository
from tia.outreach.repository import RFQRepository
from tia.requests.repository import TradeRequestRepository
from tia.requests.models import OperationalModule, RequestStage
from tia.requests.progressive_requirements import assess_product_requirements
from tia.verification.repository import VerificationRepository
from tia.analysis.repository_port import CommercialAnalysisRepository
from tia.analysis.risk_repository_port import RiskReviewRepository
from tia.analysis.operational import OperationalAnalysisEngine, OperationalAnalysisStatus, OperationalCalculationStatus
from tia.analysis.landed_cost import ProfitabilityStatus
from tia.analysis.operational_repository_port import OperationalAssessmentRepository

from .models import ReportSection, TIAReport
from .repository import TIAReportRepository


class TIAReportService:
    """Creates a traceable report from records already stored in one Business."""

    LIMITATIONS = (
        "This report summarizes stored records and source observations; it is not a legal or regulatory certification.",
        "A source statement does not independently prove legal identity, factory capability, export eligibility or destination-market access.",
        "No offer is accepted and no purchase, sale, payment or binding commitment is authorized by this report.",
        "External provider coverage and source freshness depend on the evidence actually recorded; fake-adapter tests are not live research.",
    )

    def __init__(
        self, *,
        requests: TradeRequestRepository,
        discovery: DiscoveryRepository,
        counterparties: CounterpartyRepository,
        evidence: TIAEvidenceRepository,
        verifications: VerificationRepository,
        offers: OfferRepository,
        analyses: CommercialAnalysisRepository,
        risk_reviews: RiskReviewRepository,
        rfqs: RFQRepository,
        reports: TIAReportRepository,
        operational_assessments: OperationalAssessmentRepository | None = None,
        d03_receipt_bindings=None,
    ) -> None:
        self.requests = requests
        self.discovery = discovery
        self.counterparties = counterparties
        self.evidence = evidence
        self.verifications = verifications
        self.offers = offers
        self.analyses = analyses
        self.risk_reviews = risk_reviews
        self.rfqs = rfqs
        self.reports = reports
        self.operational_assessments = operational_assessments
        self.d03_receipt_bindings = d03_receipt_bindings

    def generate(
        self, *, request_id: str, business_id: str,
        generated_by: str, generated_at: str,
        additional_open_items: tuple[str, ...] = (),
    ) -> TIAReport:
        request = self.requests.get_for_business(request_id, business_id=business_id)
        scope = request.scope
        candidates = self.discovery.list_for_request(request_id, business_id=business_id)
        offers = self.offers.list_for_request(request_id, business_id=business_id)
        analyses = self.analyses.list_for_request(request_id, business_id=business_id)
        referenced_binding_ids = {
            reference
            for analysis in analyses
            for provenance in analysis.input_provenance
            for reference in provenance.d03_receipt_binding_refs
        }
        binding_by_id = {}
        if referenced_binding_ids:
            if self.d03_receipt_bindings is None:
                raise ValueError("D03 receipt binding repository is required to render referenced analysis provenance")
            persisted_bindings = self.d03_receipt_bindings.list_for_business(
                business_id=business_id, limit=1000,
            )
            binding_by_id = {
                item.binding_id: item for item in persisted_bindings
                if item.binding_id in referenced_binding_ids
            }
            if set(binding_by_id) != referenced_binding_ids:
                raise ValueError("Report references a missing persisted D03 receipt binding")
            if any(
                item.scope != scope or item.tia_request_id != request_id
                for item in binding_by_id.values()
            ):
                raise ValueError(
                    "D03 receipt bindings must belong to the exact report Business scope and request"
                )
        operational_assessments = (
            self.operational_assessments.list_for_request(request_id, business_id=business_id)
            if self.operational_assessments is not None else ()
        )
        rfqs = self.rfqs.list_for_request(request_id, business_id=business_id)
        request_bound_inputs = (
            tuple(candidates) + tuple(offers) + tuple(analyses)
            + tuple(operational_assessments) + tuple(rfqs)
        )
        if any(item.request_id != request_id for item in request_bound_inputs):
            raise ValueError("Report inputs must belong to the exact report request")
        if any(item.scope != scope for item in operational_assessments):
            raise ValueError("Operational assessments must belong to the exact request scope")

        candidate_keys = {
            (normalize_legal_name(item.legal_name), item.country)
            for item in candidates
        }
        offer_counterparty_ids = {item.counterparty_id for item in offers}
        all_counterparties = self.counterparties.list_for_business(business_id)
        counterparties = tuple(
            item for item in all_counterparties
            if item.counterparty_id in offer_counterparty_ids
            or (item.normalized_name, item.country) in candidate_keys
        )
        if any(item.scope != scope for item in counterparties + tuple(offers)):
            raise ValueError("Report inputs must belong to the exact request scope")
        if any(item.scope != scope for item in analyses + tuple(rfqs) + tuple(candidates)):
            raise ValueError("Report inputs must belong to the exact request scope")

        verifications = tuple(
            check
            for party in counterparties
            for check in self.verifications.list_for_counterparty(
                party.counterparty_id, business_id=business_id,
            )
        )
        risk_reviews = tuple(
            review
            for offer in offers
            for review in self.risk_reviews.list_for_offer(
                offer.offer_id, business_id=business_id,
            )
        )

        if any(item.scope != scope for item in verifications + risk_reviews):
            raise ValueError(
                "Verification and risk-review records must belong to the exact report request scope"
            )

        evidence_ids = set()
        for offer in offers:
            evidence_ids.update(offer.source_evidence_ids)
        for check in verifications:
            evidence_ids.update(check.evidence_ids)
        for review in risk_reviews:
            for flag in review.flags:
                evidence_ids.update(flag.evidence_ids)
        evidence_items = tuple(
            self.evidence.get_evidence(item, business_id=business_id)
            for item in sorted(evidence_ids)
        )
        if any(item.scope != scope for item in evidence_items):
            raise ValueError("Report evidence must belong to the exact request scope")

        sections: list[ReportSection] = []
        sections.append(ReportSection(
            "1. Trade Request",
            "\n".join((
                f"- Request: {request.request_id} — {request.title}",
                f"- Buyer mode: {request.buyer_mode.value}",
                f"- Trade type: {request.trade_type.value}",
                f"- Product: {request.product.product_name} ({request.product.grade_or_intended_use or 'Grade/use not specified'})",
                f"- Supplier countries: {', '.join(request.supplier_countries) or 'Not specified'}",
                f"- Origin countries: {', '.join(request.origin_countries) or 'Not specified'}",
                f"- Buyer country: {request.buyer_country or 'Not specified'}",
                f"- Destination country: {request.destination_country or 'Not specified'}",
                f"- Transit countries: {', '.join(request.transit_countries) or 'Not specified'}",
                f"- Search target countries (legacy): {', '.join(request.target_countries) or 'Not specified'}",
                f"- Selected operational modules: {', '.join(item.value for item in request.selected_operational_modules) or 'None'}",
                f"- Annual target: {request.annual_quantity_tonnes or 'Not specified'} tonnes",
                f"- Trial lot: {request.trial_lot_min_tonnes or 'Not specified'}–{request.trial_lot_max_tonnes or 'Not specified'} tonnes",
                f"- Status: {request.status.value}",
            )),
        ))
        product_requirement_lines = [
            f"- Product family: {assess_product_requirements(request).product_family}",
        ]
        product_requirement_questions: list[str] = []
        for stage in (RequestStage.PRODUCT_MATCHING, RequestStage.COMMERCIAL_QUALIFICATION):
            assessment = assess_product_requirements(request, stage=stage)
            state = "READY" if assessment.is_ready_for_stage else "INCOMPLETE"
            product_requirement_lines.append(
                f"- {stage.value}: {state}; missing fields: "
                f"{', '.join(assessment.missing_fields) or 'none'}"
            )
            product_requirement_lines.extend(
                f"  - Clarification: {question}"
                for question in assessment.clarification_questions
            )
            product_requirement_questions.extend(assessment.clarification_questions)
        sections.append(ReportSection(
            "1A. Progressive Product Requirements",
            "\n".join(product_requirement_lines),
        ))
        candidate_body = "\n".join(
            f"- {item.legal_name} — {item.country}; roles: {', '.join(role.value for role in item.roles)}; source: {item.source_name} ({item.source_url})"
            for item in candidates
        ) or "No discovery candidates are currently stored for this request."
        sections.append(ReportSection("2. Discovery Results", candidate_body))
        party_body = "\n".join(
            f"- {item.legal_name} — {item.country}; roles: {', '.join(role.value for role in item.roles)}; status: {item.status.value}; website: {item.website_url or 'Not recorded'}"
            for item in counterparties
        ) or "No registered counterparties are linked to the discovered candidates or offers."
        sections.append(ReportSection("3. Counterparties", party_body))
        verification_body = "\n".join(
            f"- {item.counterparty_id} / {item.criterion_key}: {item.outcome.value}; reviewer: {item.reviewed_by}; evidence: {', '.join(item.evidence_ids)}; rationale: {item.rationale}"
            for item in verifications
        ) or "No criterion-level verification checks are recorded for the included counterparties."
        sections.append(ReportSection(
            "4. Verification Checks", verification_body,
            tuple(sorted({ref for item in verifications for ref in item.evidence_ids})),
        ))
        rfq_body = "\n".join(
            f"- {item.rfq_id} → {item.counterparty_id}; status: {item.status.value}; approval reference: {item.approval_request_id or 'Not submitted'}; destination: {item.destination_port}; quantity: {item.requested_quantity_tonnes} tonnes"
            for item in rfqs
        ) or "No RFQ drafts are recorded for this request."
        sections.append(ReportSection("5. RFQ Drafts & Approval References", rfq_body))
        offer_body = "\n".join(
            f"- {item.offer_id} from {item.counterparty_id}: {item.price_per_tonne} {item.currency}/tonne; quantity {item.quantity_min_tonnes}–{item.quantity_max_tonnes} tonnes; {item.incoterm_code} {item.delivery_port}; source {item.source_reference}; open questions: {', '.join(item.open_questions) or 'None recorded'}"
            for item in offers
        ) or "No supplier offers are recorded for this request."
        sections.append(ReportSection(
            "6. Supplier Offers", offer_body,
            tuple(sorted({ref for item in offers for ref in item.source_evidence_ids})),
        ))
        analysis_body = "\n".join(
            f"- {item.analysis_id}: base currency {item.base_currency}; analyst {item.analyst_id}; ranking complete: {item.ranking_complete}; ranked offers: {', '.join(item.ranked_offer_ids) or 'No complete ranking'}; results: "
            + "; ".join(
                f"{result.offer_id}={result.total_landed_cost_per_tonne if result.total_landed_cost_per_tonne is not None else 'INCOMPLETE'} {result.base_currency} (missing: {', '.join(result.missing_components) or 'none'})"
                for result in item.results
            )
            for item in analyses
        ) or "No commercial cost analysis is recorded for this request."
        sections.append(ReportSection("7. Commercial Analysis", analysis_body))
        operational_lines = []
        for assessment in operational_assessments:
            operational_lines.append(
                f"- Assessment {assessment.assessment_id} v{assessment.version}; assessed {assessment.assessed_at}; "
                f"input fingerprint {assessment.input_fingerprint}"
            )
            operational_lines.extend(
                f"  - Input {item.key}; origin: {item.origin.value}; verification: {item.verification_state.value}; "
                f"source reference: {item.source_reference or 'Not recorded'}; evidence refs: {', '.join(item.source_evidence_ids) or 'Not recorded'}; "
                f"source published: {item.source_published_at or 'Not recorded'}; observed: {item.observed_at or 'Not recorded'}; "
                f"collected: {item.collected_at or 'Not recorded'}; valid until: {item.valid_until or 'Not recorded'}; "
                f"confidence note: {item.confidence_note or 'Not recorded'}; assumption rationale: {item.assumption_rationale or 'Not recorded'}"
                for item in assessment.inputs
            )
            for result in assessment.results:
                if result.status == OperationalAnalysisStatus.NOT_SELECTED:
                    continue
                operational_lines.append(
                    f"  - {result.module.value}: {result.status.value}; "
                    f"missing inputs: {', '.join(result.missing_inputs) or 'none'}; "
                    f"stale inputs: {', '.join(result.stale_inputs) or 'none'}; "
                    f"qualified review required: {'yes' if result.qualified_review_required else 'no'}; "
                    f"calculation: {result.calculation_status.value}; "
                    f"freshness: {result.calculation_freshness_status.value}"
                )
                if result.calculation_stale_inputs:
                    operational_lines.append(
                        f"    - Expired calculation inputs: {', '.join(result.calculation_stale_inputs)}."
                    )
                if result.calculation_unknown_inputs:
                    operational_lines.append(
                        f"    - Calculation freshness unknown for: {', '.join(result.calculation_unknown_inputs)}."
                    )
                if result.calculation_ref:
                    operational_lines.append(
                        f"    - Calculation reference: {result.calculation_ref}; "
                        f"calculator: {result.calculator_id or 'legacy/unknown'}@{result.calculator_version or 'unknown'}; "
                        f"freshness checked at: {result.freshness_checked_at or 'not assessed'}."
                    )
                operational_lines.extend(f"    - Limitation: {item}" for item in result.limitations)
        operational_body = "\n".join(operational_lines) or "No operational readiness assessment is stored for this request."
        sections.append(ReportSection("7A. Operational Analysis Readiness & History", operational_body))

        latest_summary_lines = []
        if operational_assessments:
            latest_operational = operational_assessments[0]
            latest_inputs = {item.key: item for item in latest_operational.inputs}
            latest_summary_lines.append(
                f"- Latest assessment: {latest_operational.assessment_id} v{latest_operational.version}; "
                f"assessed at {latest_operational.assessed_at}."
            )
            for result in latest_operational.results:
                if result.status == OperationalAnalysisStatus.NOT_SELECTED:
                    continue
                latest_summary_lines.append(
                    f"- {result.module.value}: {result.status.value}; "
                    f"missing: {', '.join(result.missing_inputs) or 'none'}; "
                    f"stale: {', '.join(result.stale_inputs) or 'none'}; "
                    f"qualified review required: {'yes' if result.qualified_review_required else 'no'}; "
                    f"calculation: {result.calculation_status.value}; "
                    f"freshness: {result.calculation_freshness_status.value}."
                )
                if result.calculation_stale_inputs:
                    latest_summary_lines.append(
                        f"  - Expired calculation inputs: {', '.join(result.calculation_stale_inputs)}."
                    )
                if result.calculation_unknown_inputs:
                    latest_summary_lines.append(
                        f"  - Calculation freshness unknown for: {', '.join(result.calculation_unknown_inputs)}."
                    )
                if result.calculation_ref:
                    latest_summary_lines.append(
                        f"  - Calculation reference: {result.calculation_ref}; "
                        f"calculator: {result.calculator_id or 'legacy/unknown'}@{result.calculator_version or 'unknown'}; "
                        f"input fingerprint: {result.calculation_input_fingerprint or 'unversioned'}; "
                        f"freshness checked at: {result.freshness_checked_at or 'not assessed'}."
                    )
                    latest_summary_lines.extend(
                        f"  - Depends on calculation: {dependency}."
                        for dependency in result.dependency_calculation_refs
                    )
                required = OperationalAnalysisEngine._REQUIREMENTS[result.module]
                for key in required:
                    item = latest_inputs.get(key)
                    if item is None:
                        continue
                    provenance = (
                        f"origin={item.origin.value}; verification={item.verification_state.value}; "
                        f"source={item.source_reference or 'not recorded'}; "
                        f"evidence={', '.join(item.source_evidence_ids) or 'not recorded'}"
                    )
                    latest_summary_lines.append(f"  - {key}: {provenance}.")
            selected_modules = {
                result.module for result in latest_operational.results
                if result.status != OperationalAnalysisStatus.NOT_SELECTED
            }
            if {
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            }.issubset(selected_modules):
                latest_summary_lines.append(
                    "- Declared dependency: PROFITABILITY depends on LANDED_COST. "
                    "A changed landed-cost fingerprint invalidates profitability readiness; "
                    "this dependency statement does not assert a numeric recalculation."
                )
        else:
            latest_summary_lines.append("No operational assessment is available; no module readiness is inferred.")
        sections.append(ReportSection(
            "7B. Latest Operational State & Dependency Impact",
            "\n".join(latest_summary_lines),
        ))

        # Surface only the persisted, exact-reference calculation already used
        # to validate Profitability readiness. Do not recompute from mutable inputs.
        profitability_lines = []
        if operational_assessments:
            latest_operational = operational_assessments[0]
            profitability_result = next(
                (item for item in latest_operational.results
                 if item.module is OperationalModule.PROFITABILITY),
                None,
            )
            if (
                profitability_result is not None
                and profitability_result.calculation_status is OperationalCalculationStatus.COMPLETE
                and profitability_result.calculation_ref is not None
            ):
                linked_analysis = next(
                    (item for item in analyses if item.analysis_id == profitability_result.calculation_ref),
                    None,
                )
                if (
                    linked_analysis is not None
                    and linked_analysis.request_id == request_id
                    and linked_analysis.scope == scope
                    and linked_analysis.ranking_complete
                    and len(linked_analysis.profitability_results) == len(linked_analysis.results)
                    and all(
                        result.total_landed_cost_per_tonne is not None
                        for result in linked_analysis.results
                    )
                    and all(
                        result.status is ProfitabilityStatus.COMPLETE
                        and result.gross_margin_per_tonne is not None
                        and result.gross_margin_percent is not None
                        and result.landed_cost_input_fingerprint == linked_analysis.landed_cost_input_fingerprint
                        for result in linked_analysis.profitability_results
                    )
                ):
                    profitability_lines.append(
                        f"- Operational readiness: {profitability_result.status.value}; "
                        f"calculation state: {profitability_result.calculation_status.value}; "
                        f"freshness: {profitability_result.calculation_freshness_status.value}; "
                        f"freshness checked at: {profitability_result.freshness_checked_at or 'not assessed'}; "
                        f"missing operational inputs: {', '.join(profitability_result.missing_inputs) or 'none'}."
                    )
                    if profitability_result.calculation_stale_inputs:
                        profitability_lines.append(
                            f"- Expired calculation inputs: {', '.join(profitability_result.calculation_stale_inputs)}."
                        )
                    if profitability_result.calculation_unknown_inputs:
                        profitability_lines.append(
                            f"- Calculation freshness unknown for: {', '.join(profitability_result.calculation_unknown_inputs)}."
                        )
                    profitability_lines.append(
                        f"- Source analysis: {linked_analysis.analysis_id}; "
                        f"calculated at {linked_analysis.analyzed_at}; "
                        f"base currency {linked_analysis.base_currency}."
                    )
                    profitability_lines.append(
                        f"- Result contract v{linked_analysis.result_contract_version}; "
                        f"Landed Cost calculator {linked_analysis.landed_cost_calculator_id}@{linked_analysis.landed_cost_calculator_version}; "
                        f"input fingerprint {linked_analysis.landed_cost_input_fingerprint}."
                    )
                    profitability_lines.append(
                        f"- Profitability calculator {linked_analysis.profitability_calculator_id}@{linked_analysis.profitability_calculator_version}; "
                        f"input fingerprint {linked_analysis.profitability_input_fingerprint}."
                    )
                    profitability_by_offer = {
                        item.offer_id: item for item in linked_analysis.profitability_results
                    }
                    referenced_tia_evidence_ids = set()
                    for result in linked_analysis.results:
                        margin = profitability_by_offer[result.offer_id]
                        profitability_lines.append(
                            f"- Offer {result.offer_id}: landed cost "
                            f"{result.total_landed_cost_per_tonne} {result.base_currency}/tonne; "
                            f"gross margin {margin.gross_margin_per_tonne} {margin.base_currency}/tonne; "
                            f"gross margin percent {margin.gross_margin_percent}%."
                        )
                        profitability_lines.extend(
                            f"  - Assumption: {item}" for item in margin.assumptions
                        )
                        profitability_lines.extend(
                            f"  - Excluded cost: {item}" for item in margin.excluded_costs
                        )
                        for provenance in linked_analysis.input_provenance:
                            if provenance.offer_id != result.offer_id:
                                continue
                            profitability_lines.append(
                                f"  - Input provenance {provenance.input_key}: "
                                f"{provenance.value_state.value} = {provenance.value_text or 'no value'}; "
                                f"evidence IDs: {', '.join(provenance.source_evidence_ids) or 'none'}; "
                                f"mapping refs: {', '.join(provenance.source_mapping_refs) or 'not recorded'}; "
                                f"D03 receipt bindings: {', '.join(provenance.d03_receipt_binding_refs) or 'not recorded'}."
                            )
                            for binding_ref in provenance.d03_receipt_binding_refs:
                                binding = binding_by_id.get(binding_ref)
                                if binding is None or binding.tia_evidence_id not in provenance.source_evidence_ids:
                                    raise ValueError("D03 receipt binding does not match the exact source-stated input evidence")
                                referenced_tia_evidence_ids.add(binding.tia_evidence_id)
                                profitability_lines.append(
                                    f"    - D03 receipt binding {binding.binding_id}: "
                                    f"TIA evidence {binding.tia_evidence_id}; "
                                    f"D03 evidence {binding.d03_evidence_id} v{binding.d03_evidence_version} "
                                    f"({binding.d03_evidence_status.value}); "
                                    f"request {binding.tia_request_id} v{binding.tia_request_version}; "
                                    f"project link {binding.tia_project_link_id}; "
                                    f"D03 project {binding.d03_project_id} v{binding.d03_project_version}; "
                                    f"source {binding.d03_source_id} record v{binding.d03_source_record_version} "
                                    f"(source version label {binding.d03_source_version_label}); "
                                    f"document {binding.document_ref}; SHA-256 {binding.content_hash}; "
                                    f"bytes {binding.size_bytes}; verifier {binding.storage_verifier_id}; "
                                    f"verification {binding.verification_ref}; "
                                    f"policy {binding.policy_verification_ref}; "
                                    f"transfer {binding.transfer_authorization_ref}; "
                                    f"purpose {binding.purpose}; destination {binding.destination_class}; "
                                    f"verified {binding.verified_at.isoformat()}."
                                )
                            if provenance.value_state.value == "source_stated":
                                profitability_lines.append(
                                    "    - Mapping review records field-to-evidence association only; "
                                    "it is not independent claim verification or evidence-byte integrity proof."
                                )
                    if linked_analysis.landed_cost_reused_from_analysis_id:
                        profitability_lines.append(
                            f"- Landed Cost module reused prior result from {linked_analysis.landed_cost_reused_from_analysis_id}."
                        )
                    if linked_analysis.profitability_reused_from_analysis_id:
                        profitability_lines.append(
                            f"- Profitability module reused prior result from {linked_analysis.profitability_reused_from_analysis_id}."
                        )
                    profitability_lines.append(
                        "- These are persisted per-tonne results from the linked Landed Cost analysis. "
                        "No total-deal profit is projected because the saleable-quantity unit and "
                        "commercial deductions beyond the recorded cost components are not independently established."
                    )
        sections.append(ReportSection(
            "7C. Persisted Landed Cost & Profitability Outputs",
            "\n".join(profitability_lines)
            or "No validated persisted profitability calculation is available for the latest operational assessment.",
            tuple(sorted({
                binding.tia_evidence_id for binding in binding_by_id.values()
            })),
        ))
        risk_body = "\n".join(
            f"- {item.offer_id}: disposition {item.disposition.value}; reviewer {item.reviewer_id}; "
            + "; ".join(
                f"{flag.risk_key} [{flag.severity.value}]: {flag.rationale}; mitigation: {flag.mitigation or 'Not recorded'}"
                for flag in item.flags
            )
            for item in risk_reviews
        ) or "No manual offer risk reviews are recorded."
        sections.append(ReportSection(
            "8. Risk Review", risk_body,
            tuple(sorted({
                ref for item in risk_reviews for flag in item.flags
                for ref in flag.evidence_ids
            })),
        ))
        evidence_body = "\n".join(
            f"- {item.evidence_id}: {item.source_name}; collected {item.collected_at}; polarity {item.polarity.value}; source {item.source_url}; observation: {item.observation}"
            for item in evidence_items
        ) or "No source evidence is linked to the included records."
        sections.append(ReportSection(
            "9. Source Evidence Register", evidence_body,
            tuple(item.evidence_id for item in evidence_items),
        ))

        open_items = (
            list(request.open_questions)
            + list(additional_open_items)
            + product_requirement_questions
        )
        for item in rfqs:
            open_items.extend(item.open_questions)
        for item in offers:
            open_items.extend(item.open_questions)
        for item in analyses:
            for result in item.results:
                open_items.extend(
                    f"{result.offer_id}: missing cost component {key}"
                    for key in result.missing_components
                )
        for item in verifications:
            if item.outcome.value == "unverified":
                open_items.append(
                    f"{item.counterparty_id}: criterion {item.criterion_key} is unverified; collect and review source evidence."
                )
        for item in risk_reviews:
            for flag in item.flags:
                if flag.mitigation:
                    open_items.append(f"{item.offer_id}: {flag.mitigation}")
        if operational_assessments:
            latest_operational = operational_assessments[0]
            for result in latest_operational.results:
                if result.stale_inputs:
                    open_items.append(f"Operational module {result.module.value} has stale inputs; refresh: " + ", ".join(result.stale_inputs))
                if result.status == OperationalAnalysisStatus.INCOMPLETE:
                    open_items.append(f"Operational module {result.module.value} is incomplete; missing: " + ", ".join(result.missing_inputs))
                elif result.status == OperationalAnalysisStatus.REVIEW_REQUIRED:
                    open_items.append(f"Operational module {result.module.value} is ready for qualified review; no legal/customs/tax clearance is implied.")
        unique_open_items = tuple(dict.fromkeys(value for value in open_items if value.strip()))
        sections.append(ReportSection(
            "10. Open Items & Limitations",
            "\n".join([*(f"- {item}" for item in unique_open_items), *(f"- Limitation: {item}" for item in self.LIMITATIONS)])
            or "No open items recorded.",
        ))
        title = f"TIA Commercial Intelligence Report — {request.title}"
        markdown = "\n\n".join(
            [f"# {title}", f"Request: {request.request_id} | Business: {business_id} | Generated by: {generated_by} | At: {generated_at}"]
            + [f"## {section.heading}\n\n{section.body}" for section in sections]
        )
        report = TIAReport(
            report_id=f"RPT-{uuid4().hex}",
            request_id=request_id,
            scope=scope,
            generated_by=generated_by,
            generated_at=generated_at,
            title=title,
            sections=tuple(sections),
            counterparty_ids=tuple(item.counterparty_id for item in counterparties),
            discovery_candidate_ids=tuple(item.candidate_id for item in candidates),
            rfq_ids=tuple(item.rfq_id for item in rfqs),
            offer_ids=tuple(item.offer_id for item in offers),
            verification_check_ids=tuple(item.check_id for item in verifications),
            analysis_ids=tuple(item.analysis_id for item in analyses),
            risk_review_ids=tuple(item.review_id for item in risk_reviews),
            evidence_ids=tuple(item.evidence_id for item in evidence_items),
            open_items=unique_open_items,
            limitations=self.LIMITATIONS,
            markdown=markdown,
        )
        return self.reports.add(report)
