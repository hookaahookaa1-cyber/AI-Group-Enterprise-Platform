import { afterEach, describe, expect, it, vi } from "vitest";
import { tiaApi, tiaCommercialApi, TIAEvidenceInput, TIARFQInput } from "./api";

afterEach(() => vi.unstubAllGlobals());

const evidence: TIAEvidenceInput = {
  scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
  subject_type: "counterparty", subject_id: "CP-1", claim_key: "legal_identity",
  source_url: "https://example.test/company", source_name: "Synthetic source",
  collected_at: "2026-12-16T12:00:00Z", observation: "Synthetic fixture observation",
  polarity: "supports",
};

const rfq: TIARFQInput = {
  scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
  request_id: "REQ-1", counterparty_id: "CP-1", subject: "RFQ draft",
  body: "Synthetic RFQ content", requested_quantity_tonnes: "500",
  requested_delivery_terms: "CIF Shanghai", destination_port: "Shanghai",
  requested_documents: ["Company profile", "Certificate of analysis"],
};

function stubFoundationSession() {
  vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
  const fetchMock = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({ evidence_id: "EVD-1", rfq_id: "RFQ-1", status: "draft" }),
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

describe("TIA commercial workflow API", () => {
  it("records evidence against the exact counterparty and Business scope", async () => {
    const fetchMock = stubFoundationSession();
    await tiaCommercialApi.addEvidence(evidence);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/evidence");
    expect(options.method).toBe("POST");
    expect(JSON.parse(String(options.body))).toEqual(evidence);
  });

  it("loads Owner-only D03 receipt binding history for one exact request and counterparty", async () => {
    const fetchMock = stubFoundationSession();
    await tiaApi.d03ReceiptBindingHistory("REQ-1", "CP-1", "BUS-1", 50);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ-1/counterparties/CP-1/d03-receipt-bindings?business_id=BUS-1&limit=50");
    expect(options.method).toBe("GET");
    expect(options.credentials).toBe("same-origin");
  });

  it("requests a read-only D03 provenance preview for one exact TIA evidence record", async () => {
    const fetchMock = stubFoundationSession();
    await tiaApi.previewCapabilityEvidenceProvenance("REQ-1", "BUS-1", {
      counterparty_id: "CP-1", evidence_id: "EVD-1",
      family: "goods_supply_manufacture", activity: "supplies crude fish oil",
    });
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ-1/capability-evidence-provenance?business_id=BUS-1");
    expect(options.method).toBe("POST");
    expect(JSON.parse(String(options.body))).toEqual({
      counterparty_id: "CP-1", evidence_id: "EVD-1",
      family: "goods_supply_manufacture", activity: "supplies crude fish oil",
    });
    expect((options.headers as Record<string, string>)["Idempotency-Key"]).toBeUndefined();
  });

  it("records verification with the selected evidence IDs", async () => {
    const fetchMock = stubFoundationSession();
    await tiaCommercialApi.recordVerification("CP-1", "BUS-1", {
      criterion_key: "legal_identity", outcome: "inconclusive",
      evidence_ids: ["EVD-1"], rationale: "The synthetic fixture is not an authoritative registry record.",
    });
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/counterparties/CP-1/verifications?business_id=BUS-1");
    expect(JSON.parse(String(options.body))).toEqual({
      criterion_key: "legal_identity", outcome: "inconclusive",
      evidence_ids: ["EVD-1"], rationale: "The synthetic fixture is not an authoritative registry record.",
    });
  });

  it("creates RFQ drafts and submits only to the internal approval endpoint", async () => {
    const fetchMock = stubFoundationSession();
    await tiaCommercialApi.createRFQ(rfq);
    await tiaCommercialApi.submitRFQForApproval("RFQ-1", "BUS-1");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/tia/rfqs");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/tia/rfqs/RFQ-1/submit-for-approval?business_id=BUS-1");
    expect(JSON.parse(String((fetchMock.mock.calls[1][1] as RequestInit).body))).toEqual({});
  });
});


describe("TIA offer, analysis and report API", () => {
  it("captures an offer with exact request scope and evidence provenance", async () => {
    const fetchMock = stubFoundationSession();
    const payload = {
      scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
      request_id: "REQ-1", counterparty_id: "CP-1", source_reference: "controlled-mail:MSG-1",
      quoted_at: "2026-12-16T12:00:00Z", price_per_tonne: "900", currency: "USD",
      quantity_min_tonnes: "100", quantity_max_tonnes: "500", incoterm_code: "FOB",
      incoterm_version: "Incoterms 2020", delivery_port: "Callao", quality_specs: [],
      source_evidence_ids: ["EVD-1"], original_price_text: "900 USD/tonne",
      valid_until: null, payment_terms: "30% advance", lead_time_days: 20, open_questions: [],
    };
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.receiveOffer(payload);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/offers");
    expect(options.method).toBe("POST");
    expect(JSON.parse(String(options.body))).toEqual(payload);
  });

  it("sends explicit FX, costs, assumptions and exclusions to analysis", async () => {
    const fetchMock = stubFoundationSession();
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.analyze("REQ-1", "BUS-1", {
      offer_id: "OFR-1", base_currency: "USD", offer_fx_rate_to_base: "1",
      required_component_keys: ["freight", "insurance"],
      cost_components: [{ key: "freight", amount_per_tonne: "40", currency: "USD", fx_rate_to_base: "1" }],
      selling_price_per_tonne: "1100", selling_price_currency: "USD",
      selling_price_fx_rate_to_base: "1", assumptions: ["Synthetic FX assumption"],
      excluded_costs: ["Customs not supplied"],
    });
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/analyses?request_id=REQ-1&business_id=BUS-1");
    expect(JSON.parse(String(options.body))).toMatchObject({
      scenarios: [{ offer_id: "OFR-1", required_component_keys: ["freight", "insurance"] }],
    });
  });

  it("records exact Offer fact and calculation-input evidence mappings", async () => {
    const fetchMock = stubFoundationSession();
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.recordOfferFactEvidenceLink("OFR-1", {
      request_id: "REQ-1", business_id: "BUS-1", offer_version: 3,
      fact_key: "price", fact_value_snapshot: "900", evidence_id: "EVD-1",
      source_locator: "page 2, price row", extraction_method: "owner_review",
      state: "mapping_reviewed",
    });
    await tiaOfferAnalysisApi.recordAnalysisInputEvidenceLink("OFR-1", {
      request_id: "REQ-1", business_id: "BUS-1", offer_version: 3,
      input_key: "freight", input_kind: "freight", input_value_snapshot: "40",
      evidence_id: "EVD-2", source_locator: "page 1, freight row",
      extraction_method: "owner_review", unit: "per_tonne",
      currency: "USD", base_currency: "USD", state: "mapping_reviewed",
    });
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/tia/offers/OFR-1/fact-evidence-links");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/tia/offers/OFR-1/analysis-input-evidence-links");
    expect(JSON.parse(String((fetchMock.mock.calls[0][1] as RequestInit).body))).toMatchObject({
      offer_version: 3, fact_key: "price", evidence_id: "EVD-1",
    });
    expect(JSON.parse(String((fetchMock.mock.calls[1][1] as RequestInit).body))).toMatchObject({
      offer_version: 3, input_key: "freight", input_value_snapshot: "40",
    });
  });

  it("reads current-version evidence mapping history for an exact Offer", async () => {
    const fetchMock = stubFoundationSession();
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.listEvidenceMappings("OFR-1", "REQ-1", "BUS-1");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe(
      "/api/v1/tia/offers/OFR-1/evidence-mappings?request_id=REQ-1&business_id=BUS-1",
    );
  });

  it("reads one analysis through the Business-scoped read endpoint", async () => {
    const fetchMock = stubFoundationSession();
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.readAnalysis("ANL-1", "BUS-1");
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/tia/analyses/ANL-1?business_id=BUS-1");
    expect((fetchMock.mock.calls[0][1] as RequestInit).method).toBe("GET");
  });

  it("records manual risk review and generates a persisted report", async () => {
    const fetchMock = stubFoundationSession();
    const { tiaOfferAnalysisApi } = await import("./api");
    await tiaOfferAnalysisApi.recordRiskReview("OFR-1", "BUS-1", {
      disposition: "hold_for_clarification", rationale: "Synthetic review",
      flags: [{ risk_key: "source_authenticity", severity: "unknown",
        rationale: "Supplier origin is not authenticated", evidence_ids: ["EVD-1"], mitigation: "Obtain independent confirmation" }],
    });
    await tiaOfferAnalysisApi.generateReport("REQ-1", "BUS-1", ["Confirm original quotation"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/tia/offers/OFR-1/risk-reviews?business_id=BUS-1");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/tia/reports?business_id=BUS-1");
    expect(JSON.parse(String((fetchMock.mock.calls[1][1] as RequestInit).body))).toEqual({
      request_id: "REQ-1", additional_open_items: ["Confirm original quotation"],
    });
  });
});
