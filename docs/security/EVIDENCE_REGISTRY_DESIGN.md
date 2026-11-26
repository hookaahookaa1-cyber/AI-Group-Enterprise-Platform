# Evidence Registry — Phase 1 Development Reference

## Purpose
Provide a provider-neutral metadata registry for evidence attached to approval requests, business records and other governed resources. This increment separates evidence metadata and integrity checks from the eventual production object-storage provider.

## Implemented
- Immutable evidence records identify the related resource, original filename, declared media type, byte count, SHA-256 digest, opaque storage key, uploader and lifecycle status.
- Evidence content is passed to an injected `EvidenceContentStore` port. No cloud/object-storage provider is selected. The included in-memory store is ephemeral and for tests/development only.
- Registration rejects empty/non-byte content, path-bearing or unsafe filenames, unknown uploaders and content above a configurable size limit.
- New records start as `STORED_UNVERIFIED`. An integrity check reloads the stored bytes and compares both byte length and SHA-256; the result is recorded as `INTEGRITY_VERIFIED` or `INTEGRITY_FAILED`.
- Metadata and audit events persist in the SQLite reference repository; content bytes remain the responsibility of the injected storage adapter.
- Trusted application entry points derive the uploader from `TrustedRequestContext`. Evidence metadata can be inspected or integrity-checked by its uploader or the enrolled Owner.

## Explicit limitations
- A matching digest proves only that retrieved bytes match the bytes registered at ingestion. It does not prove source authenticity, legal validity, document truth, malware absence, or approval of the evidence.
- The declared media type is metadata supplied by the caller; content sniffing and malware scanning are not implemented.
- No HTTP multipart upload, virus scanner, production object storage, retention/immutability policy, encryption/key-management integration, external URL fetcher or evidence download API is implemented.
- Existing approval-request evidence references remain backward-compatible opaque references; this increment does not silently treat legacy references as verified files.
- SQLite stores metadata only, not file bytes. Production use requires an approved durable content-store adapter and operational controls.


## Approval Workflow Linkage — Follow-up Increment

- A requester may attach a registered evidence reference only while the approval request is Draft.
- The evidence record must exist, be marked `INTEGRITY_VERIFIED`, be uploaded by the requester, and be registered against that exact approval-request ID.
- Submission, independent review and final Owner decision revalidate every `evidence://` reference against the current registry status and target request.
- Unknown `evidence://` references and registered evidence with failed/unverified integrity are denied from workflow progression.
- Legacy non-`evidence://` references remain backward-compatible opaque references. They are not interpreted as registered or integrity-verified file evidence.
- Attachment is audited and the reference persists with the approval request in SQLite.


## Requester/Uploader Ownership Hardening

- Workflow progression now requires each registered `evidence://` record to be uploaded by the same registered employee who is the approval requester, in addition to integrity-verified status and exact request binding.
- This check applies even when a reference is supplied through the legacy request-creation argument rather than the explicit attach operation; the explicit attachment method remains the normal path.
