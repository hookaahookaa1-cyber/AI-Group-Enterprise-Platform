# D03 AI Research, Innovation & Technology Intelligence — Reference System Design

## Research source governance
- Maintain source ID, type, trust tier, locator, permitted use, terms, license, access policy, robots policy, retrieval mode and rate limit.
- A source is Draft until independently reviewed and Owner-approved.
- No credentials or secret material are stored in the source registry.
- Source policies are checked before any evidence capture; this service does not fetch external data itself.

## Research projects
- Record explicit research question, decision context, market/geography, time period, methodology and approved source allowlist.
- Owner approval is required before project activation.
- Project evidence must come only from the approved source allowlist.

## Evidence
- Preserve source URL, publisher, title, publication/retrieval dates, source version, extraction method, content hash and scanned object reference.
- Evidence object integrity/storage and provenance are independently verified.
- Evidence is immutable after capture; corrections require a new evidence record.

## Findings
- Every finding links to verified evidence, claim type, confidence score/rationale and limitations.
- Confidence is an analyst assessment, not a model probability.
- High-confidence claims require two independent sources or one Tier-1 primary source.
- Independent qualified review is required before a finding can enter a report.

## Reports
- Reports may include only reviewed findings from the same exact-scope project.
- Methodology, assumptions, limitations and recommendations are mandatory.
- Independent report review and separate Owner approval precede access as an approved report.
- Recommendations are decision support only; they do not approve commercial, legal or investment actions.

## Deferred integrations
Web/source retrieval, paid databases, market data, government/company registries, OCR/document scanning, research analytics and live provider adapters remain unconnected. No TIA discovery or outreach is resumed.

## Prepared final-batch acceptance
Source policy review and Owner approval; project source allowlist; evidence provenance/hash/object integrity; independent verification; high-confidence corroboration; finding review; report evidence integrity; Owner approval; exact scope; and audited reads. Tests are prepared but not run until the single final enterprise batch.


## Jurisdiction context
Research projects default to Egypt (EG) unless explicit cross-border involvement is recorded. Cross-border project activation is blocked until the activity's countries, connection type, evidence, independent reviewer determination and Owner approval are recorded.
