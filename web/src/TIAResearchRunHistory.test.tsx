import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";

import { D03EvidenceMetadata, ResearchLeadResults } from "./TIAResearchRunHistory";
import type { TIAD03ProjectEvidenceResponse } from "./api";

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

describe("D03EvidenceMetadata", () => {
  it("renders only safe D03 evidence metadata and preserves the claim-review boundary", () => {
    const result: TIAD03ProjectEvidenceResponse = {
      request_id: "REQ-1", request_version: 2, link_status: "LINKED",
      link_id: "LINK-1", project_id: "PROJ-1", project_version: 3,
      page_outcome: "complete", read_complete: true, terminal_page: true,
      next_cursor: null, count: 1,
      items: [{
        evidence_id: "EVD-1", version: 4, status: "verified", source_id: "SRC-1",
        source_url: "https://registry.example/company", publisher: "Official registry",
        title: "Company record", published_at: "2026-12-20",
        retrieved_at: "2026-12-29T10:00:00Z", verified_by: "D03-REVIEWER",
        verified_at: "2026-12-29T10:05:00Z",
      }],
    };
    const html = renderToStaticMarkup(
      <D03EvidenceMetadata result={result} loading={false} onLoadMore={() => undefined} projectId="" linking={false} onProjectIdChange={() => undefined} onLink={() => undefined} />,
    );
    expect(html).toContain("Company record");
    expect(html).toContain("Official registry");
    expect(html).toContain("VERIFIED");
    expect(html).toContain('href="https://registry.example/company"');
    expect(html).toContain("D03 evidence status does not by itself approve");
    expect(html).not.toContain("Link exact active D03 project");
    expect(html).toContain("terminal page");
    expect(html).not.toContain("document_ref");
    expect(html).not.toContain("content_hash");
    expect(html).not.toContain("object://");
  });

  it("does not link credential-bearing source URLs", () => {
    const result: TIAD03ProjectEvidenceResponse = {
      request_id: "REQ-1", request_version: 1, link_status: "LINKED",
      link_id: "LINK-1", project_id: "PROJ-1", project_version: 1,
      page_outcome: "complete", read_complete: true, terminal_page: true,
      next_cursor: null, count: 1,
      items: [{
        evidence_id: "EVD-1", version: 1, status: "captured", source_id: "SRC-1",
        source_url: "https://user:secret@registry.example/company", publisher: "Registry",
        title: "Credential URL", published_at: "2026-12-20",
        retrieved_at: "2026-12-29T10:00:00Z", verified_by: null, verified_at: null,
      }],
    };
    const html = renderToStaticMarkup(
      <D03EvidenceMetadata result={result} loading={false} onLoadMore={() => undefined} projectId="" linking={false} onProjectIdChange={() => undefined} onLink={() => undefined} />,
    );
    expect(html).not.toContain("user:secret");
    expect(html).not.toContain('href="https://registry.example/company"');
    expect(html).toContain("invalid or credential-bearing URL");
  });


  it("shows the immutable Owner-only link control only when the current request has no link", () => {
    const result: TIAD03ProjectEvidenceResponse = {
      request_id: "REQ-1", request_version: 5, link_status: "NOT_LINKED",
      link_id: null, project_id: null, project_version: null,
      page_outcome: null, read_complete: false, terminal_page: null,
      next_cursor: null, count: 0, items: [],
    };
    const html = renderToStaticMarkup(
      <D03EvidenceMetadata
        result={result} loading={false} onLoadMore={() => undefined}
        projectId="PROJ-5" linking={false}
        onProjectIdChange={() => undefined} onLink={() => undefined}
      />,
    );
    expect(html).toContain("Exact active D03 Project ID for TIA request v5");
    expect(html).toContain("PROJ-5");
    expect(html).toContain("Owner-only action");
    expect(html).toContain("A different project cannot replace this link");
  });

  it("explains missing and stale D03 project links without inventing evidence", () => {
    const result: TIAD03ProjectEvidenceResponse = {
      request_id: "REQ-1", request_version: 2, link_status: "STALE_LINK",
      link_id: null, project_id: null, project_version: null,
      page_outcome: null, read_complete: false, terminal_page: null,
      next_cursor: null, count: 0, items: [],
    };
    const html = renderToStaticMarkup(
      <D03EvidenceMetadata result={result} loading={false} onLoadMore={() => undefined} projectId="" linking={false} onProjectIdChange={() => undefined} onLink={() => undefined} />,
    );
    expect(html).toContain("earlier request version");
    expect(html).toContain("active D03 project version that is not already bound elsewhere");
    expect(html).toContain("Link exact active D03 project");
    expect(html).toContain("Owner-only action");
    expect(html).not.toContain("EVD-");
  });
});

