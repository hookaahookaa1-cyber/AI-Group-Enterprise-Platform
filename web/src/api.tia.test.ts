import { afterEach, describe, expect, it, vi } from "vitest";
import { tiaApi, TIATradeRequestInput } from "./api";

const requestPayload: TIATradeRequestInput = {
  scope: { group_id: "GRP-TEST", company_id: "CO-TEST", business_id: "BUS-TEST" },
  title: "Synthetic fish oil intake",
  buyer_mode: "buyer_first",
  product: { product_name: "Crude Fish Oil" },
  trade_type: "cross_trade",
  supplier_countries: ["Peru", "Morocco"],
  origin_countries: ["Peru"],
  target_countries: ["China"],
  transit_countries: [],
  buyer_country: "China",
  destination_country: "China",
  destination_ports: ["Shanghai"],
};

const sellerFirstPayload: TIATradeRequestInput = { ...requestPayload, buyer_mode: "seller_first" };\nconst balancedPayload: TIATradeRequestInput = { ...requestPayload, buyer_mode: "balanced" };\n\nafterEach(() => vi.unstubAllGlobals());

describe("TIA workspace API security", () => {\n  it("supports buyer-first, seller-first and balanced commercial directions", () => {\n    expect(requestPayload.buyer_mode).toBe("buyer_first");\n    expect(sellerFirstPayload.buyer_mode).toBe("seller_first");\n    expect(balancedPayload.buyer_mode).toBe("balanced");\n  });
  it("requires the Foundation CSRF cookie before sending a mutation", async () => {
    vi.stubGlobal("document", { cookie: "" });
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.createRequest(requestPayload)).rejects.toThrow(/CSRF cookie/);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("sends same-origin request creation with the CSRF cookie echoed in the header", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ request_id: "REQ-TEST" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await tiaApi.createRequest(requestPayload);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests");
    expect(options.method).toBe("POST");
    expect(options.credentials).toBe("same-origin");
    expect(new Headers(options.headers).get("x-csrf-token")).toBe("csrf-test-token");
    expect(JSON.parse(String(options.body))).toEqual(requestPayload);
  });

  it("reads stage-specific product requirements without a mutation or CSRF header", async () => {
    const assessment = {
      request_id: "REQ-1", request_version: 3, product_family: "apples",
      stage: "product_matching", is_ready_for_stage: false,
      missing_fields: ["variety", "packaging"],
      clarification_questions: ["Which variety?", "What packaging is required?"],
    };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true, json: async () => assessment,
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.productRequirements("REQ/1", "BUS 1", "product_matching"))
      .resolves.toEqual(assessment);

    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ%2F1/product-requirements?business_id=BUS%201&stage=product_matching");
    expect(options.method).toBe("GET");
    expect(options.credentials).toBe("same-origin");
    expect(new Headers(options.headers).get("x-csrf-token")).toBeNull();
    expect(options.body).toBeUndefined();
  });

  it("surfaces exact-Business authorization denial for product requirement reads", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 403 });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.productRequirements("REQ-1", "BUS-OTHER", "product_matching"))
      .rejects.toThrow(/not authorized to read this request or Business scope/);
  });

  it("keeps candidate decisions inside the exact request and Business scope", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ candidate_id: "CAN-1", status: "accepted", counterparty_id: "CP-1" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await tiaApi.decideCandidate("REQ-1", "CAN-1", "BUS-1", "accept");

    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ-1/discovery-candidates/CAN-1/decision?business_id=BUS-1");
    expect(JSON.parse(String(options.body))).toEqual({ decision: "accept" });
  });
});
