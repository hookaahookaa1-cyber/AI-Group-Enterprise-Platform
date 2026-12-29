import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";

import { ResearchLeadResults } from "./TIAResearchRunHistory";

describe("ResearchLeadResults", () => {
  it("renders every lead as lead-only and links only valid HTTP(S) sources", () => {
    const html = renderToStaticMarkup(
      <ResearchLeadResults
        heading="Initial research leads"
        providerId="you-web-search"
        leads={[
          {
            lead_id: "lead-1",
            query_id: "query-1",
            title: "Example exporter",
            url: "https://example.test/exporter",
          },
          {
            lead_id: "lead-2",
            query_id: "query-2",
            title: "Unsafe source",
            url: "javascript:alert(1)",
          },
          {
            lead_id: "lead-3",
            query_id: "query-3",
            title: "Credential-bearing source",
            url: "https://user:secret@example.test/private",
          },
        ]}
      />,
    );

    expect(html).toContain("Example exporter");
    expect(html).toContain("query-1");
    expect(html).toContain('href="https://example.test/exporter"');
    expect(html).toContain("Unsafe source");
    expect(html).toContain("query-2");
    expect(html).toContain("Credential-bearing source");
    expect(html).toContain("query-3");
    expect(html).not.toContain("user:secret");
    expect(html).not.toContain('href="javascript:alert(1)"');
    expect(html).toContain("Source link omitted");
    expect(html).toContain("LEAD ONLY");
    expect(html).toContain("not verified identities");
    expect(html).toContain("shown for this session only");
  });

  it("states when an execution returned no leads", () => {
    const html = renderToStaticMarkup(
      <ResearchLeadResults heading="Retry leads" providerId="exa-lite" leads={[]} />,
    );
    expect(html).toContain("No leads were returned in this execution.");
    expect(html).toContain("0 discovered lead(s)");
  });
});
