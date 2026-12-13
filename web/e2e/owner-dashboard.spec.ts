import { expect, test } from "@playwright/test";

const candidates = {
  items: [
    {
      candidate_id: "candidate-1",
      provider_id: "local-provider",
      model_id: "research-model",
      tier: "free",
      status: "verified",
      context_window_tokens: 32000,
      input_price_per_million: "0",
      output_price_per_million: "0",
      capabilities: [],
      rate_limit_notes: null,
      privacy_notes: null,
      region_notes: null,
      strengths: [],
      limitations: [],
      sources: [],
      last_verified_at: "2026-12-01T10:00:00Z",
      version: 1,
      recorded_at: "2026-12-01T10:00:00Z",
    },
    {
      candidate_id: "candidate-2",
      provider_id: "another-provider",
      model_id: "general-model",
      tier: "free",
      status: "research",
      context_window_tokens: null,
      input_price_per_million: null,
      output_price_per_million: null,
      capabilities: [],
      rate_limit_notes: null,
      privacy_notes: null,
      region_notes: null,
      strengths: [],
      limitations: [],
      sources: [],
      last_verified_at: null,
      version: 1,
      recorded_at: "2026-12-01T10:00:00Z",
    },
  ],
};

const evaluations = {
  items: [
    {
      evaluation_id: "evaluation-1",
      provider_id: "local-provider",
      model_id: "research-model",
      dataset_version: "fixture-v1",
      started_at: "2026-12-01T10:00:00Z",
      completed_at: "2026-12-01T10:01:00Z",
      pass_rate: "0.9",
      mean_factual_accuracy: "0.9",
      mean_evidence_discipline: "0.95",
      mean_language_quality: "0.85",
      p95_latency_ms: 1200,
      total_estimated_cost: "0",
      results: [],
    },
  ],
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/ai/model-candidates", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(candidates) }),
  );
  await page.route("**/api/v1/ai/model-evaluations", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(evaluations) }),
  );
  await page.route("**/api/v1/ai/model-recommendations**", route =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        dataset_version: "fixture-v1",
        generated_for: "playwright",
        recommendation: null,
        comparisons: [],
        confidence: "low",
        limitations: ["Playwright fixture data only."],
      }),
    }),
  );
});

test("loads the real dashboard shell and displays API-backed overview data", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Model overview" })).toBeVisible();
  await expect(page.getByText("Registered candidates")).toBeVisible();
  await expect(page.getByText("2", { exact: true })).toBeVisible();
  await expect(page.getByText("Evaluation runs")).toBeVisible();
  await expect(page.locator(".metrics").getByText("90.0%", { exact: true })).toBeVisible();
  await expect(page.getByText("Playwright fixture data only.")).toBeVisible();
});

test("navigates to the candidate catalogue and filters visible records", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Model catalogue" }).click();

  await expect(page.getByRole("heading", { name: "Model catalogue" })).toBeVisible();
  await expect(page.getByText("research-model")).toBeVisible();
  await expect(page.getByText("general-model")).toBeVisible();

  await page.getByRole("textbox", { name: "Filter candidates" }).fill("another-provider");

  await expect(page.getByText("general-model")).toBeVisible();
  await expect(page.getByText("research-model")).toHaveCount(0);
});

test("refreshes data without leaving the dashboard", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Refresh data/ }).click();

  await expect(page.getByRole("heading", { name: "Model overview" })).toBeVisible();
  await expect(page.getByText("Evaluation runs")).toBeVisible();
});
test("loads read-only TIA research coverage without selecting sources", async ({ page }) => {
  const coverage = {
    request_id: "REQ-001",
    request_version: 3,
    scope: { group_id: "GRP-1", company_id: "CMP-1", business_id: "BUS-001" },
    outcome: "unknown",
    read_complete: true,
    is_blocked: true,
    blocking_gaps: ["Coverage matching authority is not approved."],
    gap_codes: ["TAXONOMY_NOT_APPROVED"],
    selected_source_ids: [],
    requirements: [{
      geography_role: "supplier",
      country: "Peru",
      product: "Crude Fish Oil",
      coverage_state: "unknown",
      source_ids: [],
    }],
    source_coverage: [],
  };
  await page.route("**/api/v1/tia/requests/REQ-001/research-coverage?business_id=BUS-001", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(coverage) }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "TIA research coverage" }).click();
  await expect(page.getByRole("heading", { name: "TIA research coverage" })).toBeVisible();
  await page.getByLabel("Trade request ID").fill("REQ-001");
  await page.getByLabel("Business ID").fill("BUS-001");
  await page.getByRole("button", { name: "Load coverage" }).click();

  await expect(page.getByText("REQ-001 · v3")).toBeVisible();
  await expect(page.getByText("Peru", { exact: true })).toBeVisible();
  await expect(page.getByText("Coverage matching authority is not approved.")).toBeVisible();
  await expect(page.getByText("No approved source-coverage assertions were returned. This is not evidence of NO_MATCH.")).toBeVisible();
  await expect(page.getByText("None", { exact: true }).last()).toBeVisible();
});

test("keeps TIA research coverage unavailable when D03 fails closed", async ({ page }) => {
  await page.route("**/api/v1/tia/requests/REQ-OUTAGE/research-coverage?business_id=BUS-001", route =>
    route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ detail: "unavailable" }) }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "TIA research coverage" }).click();
  await page.getByLabel("Trade request ID").fill("REQ-OUTAGE");
  await page.getByLabel("Business ID").fill("BUS-001");
  await page.getByRole("button", { name: "Load coverage" }).click();

  await expect(page.getByRole("alert")).toContainText("No partial coverage data was returned.");
});
