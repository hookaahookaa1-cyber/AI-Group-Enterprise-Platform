import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";

import TIACommercialWorkflow from "./TIACommercialWorkflow";

describe("TIACommercialWorkflow ClaimAssessment panel", () => {
  it("presents Owner-attributed assessment and the non-truth-promotion boundary", () => {
    const html = renderToStaticMarkup(
      <TIACommercialWorkflow
        requestId="REQ-1"
        counterpartyId="CP-1"
        groupId="GRP-1"
        companyId="CO-1"
        businessId="BUS-1"
        counterpartyName="Example Exporter"
      />,
    );
    expect(html).toContain("Owner claim assessment");
    expect(html).toContain("Record Owner assessment");
    expect(html).toContain("Claim assessment history");
    expect(html).toContain("Owner-only action");
    expect(html).toContain("not automatic verification");
    expect(html).toContain("confirmed");
    expect(html).toContain("corroborated");
  });
});
