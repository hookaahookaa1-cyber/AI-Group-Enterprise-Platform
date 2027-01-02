import { afterEach, describe, expect, it, vi } from "vitest";
import {
  tiaApi, tiaCommercialApi, TIATradeRequestInput, TIAClaimAssessmentInput,
  TIAResearchAttemptAlreadyClaimedError,
} from "./api";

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

const sellerFirstPayload: TIATradeRequestInput = { ...requestPayload, buyer_mode: "seller_first" };
const balancedPayload: TIATradeRequestInput = { ...requestPayload, buyer_mode: "balanced" };

afterEach(() => vi.unstubAllGlobals());

describe("TIA workspace API security", () => {
  it("supports buyer-first, seller-first and balanced commercial directions", () => {
    expect(requestPayload.buyer_mode).toBe("buyer_first");
    expect(sellerFirstPayload.buyer_mode).toBe("seller_first");
    expect(balancedPayload.buyer_mode).toBe("balanced");
  });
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

  it("previews a Research Desk plan and prepares a separately idempotent disclosure", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const plan = { request_id: "REQ-1", request_version: 2, disposition: "READY", query_count: 3 };
    const disclosure = { approval_request_id: "APR-1", approval_status: "pending" };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => plan })
      .mockResolvedValueOnce({ ok: true, json: async () => disclosure });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.planResearchDesk("REQ-1", "BUS-1")).resolves.toEqual(plan);
    await expect(tiaApi.prepareResearchDisclosure("REQ-1", "BUS-1", "disclosure-key-1"))
      .resolves.toEqual(disclosure);

    const [planUrl, planOptions] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(planUrl).toBe("/api/v1/tia/requests/REQ-1/research-desk/plan?business_id=BUS-1");
    expect(planOptions.method).toBe("POST");
    expect(new Headers(planOptions.headers).get("x-csrf-token")).toBe("csrf-test-token");
    const [disclosureUrl, disclosureOptions] = fetchMock.mock.calls[1] as [string, RequestInit];
    expect(disclosureUrl).toBe("/api/v1/tia/requests/REQ-1/research-desk/disclosure?business_id=BUS-1");
    expect(new Headers(disclosureOptions.headers).get("Idempotency-Key")).toBe("disclosure-key-1");
  });

  it("executes only with a separate idempotency key from disclosure preparation", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true, json: async () => ({ run_id: "TRUN-1", coverage_persistence_status: "PERSISTED" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    await tiaApi.runResearchDesk("REQ-1", "BUS-1", "execution-key-1");
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ-1/research-desk/run?business_id=BUS-1");
    expect(new Headers(options.headers).get("Idempotency-Key")).toBe("execution-key-1");
  });

  it("prepares and executes an exact prior-run retry with separate idempotency keys", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const disclosure = { prior_run_id: "TRUN-1", approval_request_id: "APR-RETRY", approval_status: "pending" };
    const run = { run_id: "TRUN-2", prior_run_id: "TRUN-1", coverage_persistence_status: "PERSISTED" };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => disclosure })
      .mockResolvedValueOnce({ ok: true, json: async () => run });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.prepareResearchRetry(
      "REQ-1", "BUS-1", "TRUN-1", ["q2", "q3"], "retry-disclosure-key",
    )).resolves.toEqual(disclosure);
    await expect(tiaApi.runResearchRetry(
      "REQ-1", "BUS-1", "TRUN-1", ["q2", "q3"], "retry-execution-key",
    )).resolves.toEqual(run);

    const [disclosureUrl, disclosureOptions] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(disclosureUrl).toBe("/api/v1/tia/requests/REQ-1/research-desk/retry-disclosure?business_id=BUS-1");
    expect(new Headers(disclosureOptions.headers).get("Idempotency-Key")).toBe("retry-disclosure-key");
    expect(JSON.parse(String(disclosureOptions.body))).toEqual({ prior_run_id: "TRUN-1", query_ids: ["q2", "q3"] });
    const [runUrl, runOptions] = fetchMock.mock.calls[1] as [string, RequestInit];
    expect(runUrl).toBe("/api/v1/tia/requests/REQ-1/research-desk/retry?business_id=BUS-1");
    expect(new Headers(runOptions.headers).get("Idempotency-Key")).toBe("retry-execution-key");
  });

  it("preserves typed duplicate retry-claim identity from the API conflict", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => ({
        detail: {
          code: "tia_research_attempt_already_claimed",
          run_id: "TRUN-CLAIMED",
          next_action: "read_research_run_history_or_retry_for_durable_replay",
        },
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.runResearchRetry(
      "REQ-1", "BUS-1", "TRUN-PRIOR", ["q2"], "retry-execution-key",
    )).rejects.toMatchObject({
      name: "TIAResearchAttemptAlreadyClaimedError",
      runId: "TRUN-CLAIMED",
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("reads payload-free Research Desk run history in the exact Business scope", async () => {
    const history = {
      request_id: "REQ-1", count: 1, items: [{
        run_id: "TRUN-1", request_version: 4, plan_digest: "plan-digest",
        payload_digest: "payload-digest", run_status: "PARTIAL",
        created_at: "2026-12-29T12:00:00Z", prior_run_id: null,
        planned_query_ids: ["q1", "q2"], attempted_query_ids: ["q1"],
        completed_query_ids: ["q1"], incomplete_query_ids: [],
        not_started_query_ids: ["q2"], retryable_query_ids: [],
        eligible_retry_query_ids: ["q2"], provider_attempts: [],
      }],
    };
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => history });
    vi.stubGlobal("fetch", fetchMock);

    await expect(tiaApi.researchRuns("REQ/1", "BUS 1", 25)).resolves.toEqual(history);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/requests/REQ%2F1/research-desk/runs?business_id=BUS%201&limit=25");
    expect(options.method).toBe("GET");
    expect(options.credentials).toBe("same-origin");
    expect(new Headers(options.headers).get("x-csrf-token")).toBeNull();
  });

  it("surfaces Business-scope denial for Research Desk run history", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 403 }));
    await expect(tiaApi.researchRuns("REQ-1", "BUS-OTHER"))
      .rejects.toThrow(/cannot read this request or Business scope/);
  });

  it("reads Business-scoped counterparty ClaimAssessment history", async () => {
    const history = { items: [], count: 0 };
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => history });
    vi.stubGlobal("fetch", fetchMock);
    await expect(tiaCommercialApi.listClaimAssessments("CP/1", "BUS 1")).resolves.toEqual(history);
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/counterparties/CP%2F1/claim-assessments?business_id=BUS%201&limit=200");
    expect(options.method).toBe("GET");
    expect(options.credentials).toBe("same-origin");
  });

  it("sends Owner ClaimAssessment with CSRF and stable idempotency key", async () => {
    vi.stubGlobal("document", { cookie: "__Host-ai_group_csrf=csrf-test-token" });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ assessment_id: "ASM-1", classification: "unverified" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    const payload: TIAClaimAssessmentInput = {
      scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
      subject_type: "counterparty", subject_id: "CP-1", claim_key: "export_capability",
      classification: "unverified", evidence_ids: ["EVD-1"],
      rationale: "The supplier page states export activity; verification remains outstanding.",
    };
    await tiaCommercialApi.assessClaim(payload, "stable-assessment-key");
    const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/tia/claim-assessments");
    expect(options.method).toBe("POST");
    expect(new Headers(options.headers).get("Idempotency-Key")).toBe("stable-assessment-key");
    expect(new Headers(options.headers).get("x-csrf-token")).toBe("csrf-test-token");
    expect(JSON.parse(String(options.body))).toEqual(payload);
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
