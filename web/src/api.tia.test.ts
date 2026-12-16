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

afterEach(() => vi.unstubAllGlobals());

describe("TIA workspace API security", () => {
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
