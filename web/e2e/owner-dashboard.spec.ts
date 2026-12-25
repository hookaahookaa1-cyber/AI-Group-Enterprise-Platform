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
  await expect(page.getByText(/Selected source IDs: None/)).toBeVisible();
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


test("loads scoped TIA requests and discovery candidates without triggering live research", async ({ page }) => {
  const request = {
    request_id: "REQ-MVP-1",
    scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
    title: "Crude fish oil cross trade",
    buyer_mode: "buyer_first",
    product: { product_name: "Crude Fish Oil", grade_or_intended_use: null, other_requirements: [] },
    target_countries: [],
    annual_quantity_tonnes: null,
    destination_ports: ["Shanghai"],
    trade_type: "cross_trade",
    supplier_countries: ["Peru"],
    origin_countries: [],
    buyer_country: "China",
    destination_country: "China",
    transit_countries: [],
    selected_operational_modules: [],
    open_questions: [],
    status: "draft",
    version: 1,
    created_at: "2026-12-16T10:00:00Z",
    completeness: { missing_fields: [], open_questions: [] },
  };
  await page.route("**/api/v1/tia/requests?business_id=BUS-1&limit=200", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [request], count: 1 }) }),
  );
  await page.route("**/api/v1/tia/requests/REQ-MVP-1/discovery-candidates?business_id=BUS-1&limit=200", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        items: [{
          candidate_id: "CAN-1", request_id: "REQ-MVP-1", legal_name: "Andes Marine Oils",
          country: "Peru", roles: ["supplier"], source_url: "https://example.test/company",
          source_name: "Synthetic source fixture", discovered_at: "2026-12-16T10:00:00Z",
          website_url: null, status: "discovered",
        }],
        count: 1,
      }),
    }),
  );
  await page.route("**/api/v1/tia/requests/REQ-MVP-1/product-requirements?business_id=BUS-1&stage=product_matching", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        request_id: "REQ-MVP-1", request_version: 1, product_family: "crude_fish_oil",
        stage: "product_matching", is_ready_for_stage: false,
        missing_fields: ["grade_or_intended_use", "epa_dha_min_pct", "ffa_max_pct", "totox_max"],
        clarification_questions: ["Confirm the required grade and intended use.", "What minimum EPA+DHA percentage is required?"],
      }),
    }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "TIA trade workspace" }).click();
  await page.getByLabel("Group ID").fill("GRP-1");
  await page.getByLabel("Business ID").fill("BUS-1");
  await page.getByRole("button", { name: "Load requests" }).click();

  await expect(page.getByText("Crude fish oil cross trade")).toBeVisible();
  await page.getByRole("button", { name: /REQ-MVP-1/ }).click();
  await expect(page.getByText("Andes Marine Oils")).toBeVisible();
  await expect(page.getByText("Synthetic source fixture")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Progressive product requirements" })).toBeVisible();
  await expect(page.getByText("epa_dha_min_pct", { exact: true })).toBeVisible();
  await expect(page.getByText("What minimum EPA+DHA percentage is required?")).toBeVisible();
  await expect(page.getByRole("button", { name: "Accept" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Reject" })).toBeVisible();
});

test("requires a Foundation CSRF cookie before TIA request creation", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "TIA trade workspace" }).click();
  await page.getByLabel("Group ID").fill("GRP-1");
  await page.getByLabel("Business ID").fill("BUS-1");
  await page.getByLabel("Request title").fill("Synthetic request");
  await page.getByLabel("Product / service").fill("Crude Fish Oil");
  await page.getByRole("button", { name: "Create request" }).click();

  await expect(page.getByRole("alert")).toContainText("Foundation session and CSRF cookie are required");
});


test("runs counterparty evidence, verification and RFQ approval handoff without dispatch", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(document, "cookie", {
      configurable: true,
      get: () => "__Host-ai_group_csrf=csrf-playwright-fixture",
    });
  });
  const request = {
    request_id: "REQ-COMM-1",
    scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
    title: "Crude fish oil cross trade",
    buyer_mode: "buyer_first",
    product: { product_name: "Crude Fish Oil", grade_or_intended_use: null, other_requirements: [] },
    target_countries: ["China"], annual_quantity_tonnes: null, destination_ports: ["Shanghai"],
    trade_type: "cross_trade", supplier_countries: ["Peru"], origin_countries: ["Peru"],
    buyer_country: "China", destination_country: "China", transit_countries: [],
    selected_operational_modules: [], open_questions: [], status: "draft", version: 1,
    created_at: "2026-12-16T10:00:00Z", completeness: { missing_fields: [], open_questions: [] },
  };
  await page.route("**/api/v1/tia/requests?business_id=BUS-1&limit=200", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [request], count: 1 }) }),
  );
  await page.route("**/api/v1/tia/requests/REQ-COMM-1/discovery-candidates?business_id=BUS-1&limit=200", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        items: [{
          candidate_id: "CAN-COMM-1", request_id: "REQ-COMM-1", legal_name: "Andes Marine Oils",
          country: "Peru", roles: ["supplier"], source_url: "https://example.test/company",
          source_name: "Synthetic source fixture", discovered_at: "2026-12-16T10:00:00Z",
          website_url: null, status: "discovered",
        }], count: 1,
      }),
    }),
  );
  await page.route("**/api/v1/tia/requests/REQ-COMM-1/discovery-candidates/CAN-COMM-1/decision?business_id=BUS-1", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({ candidate_id: "CAN-COMM-1", request_id: "REQ-COMM-1", status: "accepted", counterparty_id: "CP-COMM-1" }),
    }),
  );
  await page.route("**/api/v1/tia/counterparties/CP-COMM-1/evidence?business_id=BUS-1&limit=200", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], count: 0 }) }),
  );
  await page.route("**/api/v1/tia/counterparties/CP-COMM-1/verifications?business_id=BUS-1&limit=200", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], count: 0 }) }),
  );
  await page.route("**/api/v1/tia/evidence", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        evidence_id: "EVD-COMM-1", subject_type: "counterparty", subject_id: "CP-COMM-1",
        claim_key: "legal_identity", source_url: "https://example.test/company", source_name: "Synthetic source",
        collected_at: "2026-12-16T10:00:00Z", observation: "Synthetic company identity record.",
        polarity: "supports", source_published_at: null, source_context: "",
      }),
    }),
  );
  await page.route("**/api/v1/tia/counterparties/CP-COMM-1/verifications?business_id=BUS-1", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        check_id: "CHK-COMM-1", counterparty_id: "CP-COMM-1", criterion_key: "legal_identity",
        outcome: "inconclusive", evidence_ids: ["EVD-COMM-1"],
        rationale: "Synthetic evidence only.", reviewed_by: "fixture", reviewed_at: "2026-12-16T10:00:00Z",
      }),
    }),
  );
  await page.route("**/api/v1/tia/rfqs", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        rfq_id: "RFQ-COMM-1", request_id: "REQ-COMM-1", counterparty_id: "CP-COMM-1",
        subject: "Synthetic RFQ", body: "Synthetic draft", status: "draft", approval_request_id: null,
        requested_quantity_tonnes: "500", requested_delivery_terms: "CIF Shanghai", destination_port: "Shanghai",
      }),
    }),
  );
  await page.route("**/api/v1/tia/rfqs/RFQ-COMM-1/submit-for-approval?business_id=BUS-1", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        rfq_id: "RFQ-COMM-1", request_id: "REQ-COMM-1", counterparty_id: "CP-COMM-1",
        subject: "Synthetic RFQ", body: "Synthetic draft", status: "ready_for_approval",
        approval_request_id: "APR-COMM-1", requested_quantity_tonnes: "500",
        requested_delivery_terms: "CIF Shanghai", destination_port: "Shanghai",
      }),
    }),
  );

  await page.route("**/api/v1/tia/offers?request_id=REQ-COMM-1&business_id=BUS-1&limit=200", route =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], count: 0 }) }),
  );
  await page.route("**/api/v1/tia/offers", route => {
    if (route.request().method() === "GET") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], count: 0 }) });
    }
    return route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        offer_id: "OFR-COMM-1", request_id: "REQ-COMM-1", counterparty_id: "CP-COMM-1",
        scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
        source_reference: "controlled-mail:MSG-1", quoted_at: "2026-12-16T10:00:00Z",
        price_per_tonne: "900", currency: "USD", quantity_min_tonnes: "100",
        quantity_max_tonnes: "500", incoterm_code: "FOB", incoterm_version: "Incoterms 2020",
        delivery_port: "Callao", quality_specs: [], source_evidence_ids: ["EVD-COMM-1"],
        created_by: "fixture", created_at: "2026-12-16T10:00:00Z", original_price_text: "900 USD/tonne",
        valid_until: null, payment_terms: "30% advance", lead_time_days: 20, open_questions: [], status: "received",
      }),
    });
  });
  await page.route("**/api/v1/tia/analyses/ANL-COMM-1?business_id=BUS-1", route =>
    route.fulfill({
      status: 200, contentType: "application/json",
      body: JSON.stringify({
        analysis_id: "ANL-COMM-1", request_id: "REQ-COMM-1",
        scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
        base_currency: "USD", analyst_id: "fixture", analyzed_at: "2026-12-16T10:00:00Z",
        input_provenance: [{
          provenance_id: "AIP-FREIGHT-1", analysis_id: "ANL-COMM-1", offer_id: "OFR-COMM-1",
          input_key: "freight", input_kind: "freight", value_state: "unknown", value_text: null,
          unit: "per_tonne", currency: "USD", base_currency: "USD", source_reference: null,
          source_evidence_ids: [], source_observed_at: null, collected_at: null, valid_until: null,
          provider: null, assumption_rationale: null, recorded_by: "fixture", recorded_at: "2026-12-16T10:00:00Z",
        }],
        scenario_snapshots: [{
          offer_id: "OFR-COMM-1", offer_source_evidence_ids: ["EVD-COMM-1"],
          offer_price_per_tonne: "900", offer_currency: "USD", offer_fx_rate_to_base: "1",
          required_component_keys: ["freight", "insurance"], cost_components: [],
          selling_price_per_tonne: null, selling_price_currency: null, selling_price_fx_rate_to_base: null,
          assumptions: ["Synthetic FX assumption"], excluded_costs: ["Customs not supplied"],
        }],
        results: [{
          offer_id: "OFR-COMM-1", base_currency: "USD", status: "incomplete",
          base_price_per_tonne: "900", additional_costs_per_tonne: "0",
          total_landed_cost_per_tonne: null, missing_components: ["freight", "insurance"],
          gross_margin_per_tonne: null, gross_margin_percent: null,
          assumptions: ["Synthetic FX assumption"], excluded_costs: ["Customs not supplied"],
        }],
        ranked_offer_ids: [], ranking_complete: false,
      }),
    }),
  );
  await page.route("**/api/v1/tia/analyses?request_id=REQ-COMM-1&business_id=BUS-1", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        analysis_id: "ANL-COMM-1", request_id: "REQ-COMM-1",
        scope: { group_id: "GRP-1", company_id: "CO-1", business_id: "BUS-1" },
        base_currency: "USD", analyst_id: "fixture", analyzed_at: "2026-12-16T10:00:00Z",
        results: [{
          offer_id: "OFR-COMM-1", base_currency: "USD", status: "incomplete",
          base_price_per_tonne: "900", additional_costs_per_tonne: "0",
          total_landed_cost_per_tonne: null, missing_components: ["freight", "insurance", "customs_and_port"],
          gross_margin_per_tonne: null, gross_margin_percent: null,
          assumptions: ["Synthetic FX assumption"], excluded_costs: ["Customs not supplied"],
        }], ranked_offer_ids: [], ranking_complete: false,
      }),
    }),
  );
  await page.route("**/api/v1/tia/offers/OFR-COMM-1/risk-reviews?business_id=BUS-1", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        review_id: "RSK-COMM-1", offer_id: "OFR-COMM-1", reviewer_id: "fixture",
        reviewed_at: "2026-12-16T10:00:00Z", disposition: "hold_for_clarification",
        rationale: "Synthetic review", flags: [{
          risk_key: "source_authenticity", severity: "unknown",
          rationale: "Supplier origin is not authenticated", evidence_ids: ["EVD-COMM-1"],
          mitigation: "Obtain independent confirmation",
        }],
      }),
    }),
  );
  await page.route("**/api/v1/tia/reports?business_id=BUS-1", route =>
    route.fulfill({
      status: 201, contentType: "application/json",
      body: JSON.stringify({
        report_id: "RPT-COMM-1", request_id: "REQ-COMM-1", title: "Synthetic trade report",
        generated_at: "2026-12-16T10:00:00Z", sections: [],
        counterparty_ids: ["CP-COMM-1"], discovery_candidate_ids: ["CAN-COMM-1"],
        rfq_ids: ["RFQ-COMM-1"], offer_ids: ["OFR-COMM-1"],
        verification_check_ids: ["CHK-COMM-1"], analysis_ids: ["ANL-COMM-1"],
        risk_review_ids: ["RSK-COMM-1"], evidence_ids: ["EVD-COMM-1"],
        open_items: ["Confirm original quotation"], limitations: ["Synthetic test data only"],
        markdown: "# Synthetic trade report\n\nNo external dispatch occurred.",
      }),
    }),
  );

  page.on("dialog", dialog => dialog.accept());
  await page.goto("/");
  await page.getByRole("button", { name: "TIA trade workspace" }).click();
  await page.getByLabel("Group ID").fill("GRP-1");
  await page.getByLabel("Business ID").fill("BUS-1");
  await page.getByRole("button", { name: "Load requests" }).click();
  await page.getByRole("button", { name: /REQ-COMM-1/ }).click();
  await page.getByRole("button", { name: "Accept" }).click();

  await expect(page.getByRole("heading", { name: "Counterparty evidence & approval handoff" })).toBeVisible();
  await page.getByLabel("Source name").fill("Synthetic source");
  await page.getByLabel("Source URL").fill("https://example.test/company");
  await page.getByLabel("Observed information").fill("Synthetic company identity record.");
  await page.getByRole("button", { name: "Record evidence" }).click();
  await expect(page.getByText(/Evidence recorded: EVD-COMM-1/)).toBeVisible();

  await page.locator(".tia-evidence-item input").check();
  await page.getByLabel("Rationale", { exact: true }).first().fill("Synthetic evidence only; further independent authority is required.");
  await page.getByRole("button", { name: "Record verification" }).click();
  await expect(page.getByText(/Verification recorded: CHK-COMM-1/)).toBeVisible();

  await page.getByLabel("Requested quantity (tonnes)").fill("500");
  await page.getByLabel("Delivery terms").fill("CIF Shanghai");
  await page.getByLabel("Destination port", { exact: true }).fill("Shanghai");
  await page.getByLabel("RFQ body").fill("Please provide a formal quotation and supporting documents.");
  await page.getByRole("button", { name: "Save RFQ draft" }).click();
  await expect(page.getByText("RFQ-COMM-1", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Submit for approval" }).click();
  await expect(page.getByText(/Approval handoff recorded: APR-COMM-1/)).toBeVisible();
  await expect(page.getByText(/No supplier dispatch occurred/)).toBeVisible();

  await page.getByLabel("Source reference").fill("controlled-mail:MSG-1");
  await page.getByLabel("Price per tonne").fill("900");
  await page.getByLabel("Currency", { exact: true }).fill("USD");
  await page.getByLabel("Minimum quantity (tonnes)").fill("100");
  await page.getByLabel("Maximum quantity (tonnes)").fill("500");
  await page.getByLabel("Incoterm").fill("FOB");
  await page.getByLabel("Delivery port").fill("Callao");
  await page.getByLabel("Evidence reference").first().selectOption("EVD-COMM-1");
  await page.getByRole("button", { name: "Capture offer" }).click();
  await expect(page.getByText(/Offer captured: OFR-COMM-1/)).toBeVisible();

  await page.getByLabel("Freight / tonne").fill("40");
  await page.getByLabel("Assumptions (one per line)").fill("Synthetic FX assumption");
  await page.getByRole("button", { name: "Record analysis" }).click();
  await expect(page.getByText(/Commercial analysis recorded: ANL-COMM-1/)).toBeVisible();
  await expect(page.getByText(/INCOMPLETE/)).toBeVisible();
  await page.getByRole("button", { name: "Open saved analysis" }).click();
  await expect(page.getByText("AIP-FREIGHT-1")).toBeVisible();
  await expect(page.getByText("UNKNOWN — no value recorded")).toBeVisible();
  await expect(page.getByText("Offer evidence references: EVD-COMM-1")).toBeVisible();
  await expect(page.getByText(/Mapping refs identify persisted field-to-evidence associations/)).toBeVisible();

  // A later authorization denial must clear any previously displayed record.
  await page.route("**/api/v1/tia/analyses/ANL-COMM-1?business_id=BUS-1", route =>
    route.fulfill({ status: 403, contentType: "application/json", body: JSON.stringify({ detail: "tia_access_denied" }) }),
    { times: 1 },
  );
  await page.getByRole("button", { name: "Open saved analysis" }).click();
  await expect(page.locator(".tia-analysis-detail").getByRole("alert")).toContainText("not authorized to read this analysis");
  await expect(page.getByText("AIP-FREIGHT-1")).toHaveCount(0);

  await page.getByLabel("Rationale", { exact: true }).last().fill("Synthetic review; independent supplier confirmation remains outstanding.");
  await page.getByRole("button", { name: "Record risk review" }).click();
  await expect(page.getByText(/Manual risk review recorded: RSK-COMM-1/)).toBeVisible();

  await page.getByLabel("Additional open items (one per line)").fill("Confirm original quotation");
  await page.getByRole("button", { name: "Generate persisted report" }).click();
  await expect(page.locator(".tia-report").getByText(/RPT-COMM-1/)).toBeVisible();
  await expect(page.getByText("Synthetic test data only")).toBeVisible();
});
