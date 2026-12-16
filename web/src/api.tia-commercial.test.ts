import { afterEach, describe, expect, it, vi } from "vitest";
import { tiaCommercialApi, TIAEvidenceInput, TIARFQInput } from "./api";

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
