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
- Submission and final Owner decision revalidate every `evidence://` reference against the current registry status and target request. Optional functional assessment may also revalidate them, but no independent human reviewer is required.
- Unknown `evidence://` references and registered evidence with failed/unverified integrity are denied from workflow progression.
- Legacy non-`evidence://` references remain backward-compatible opaque references. They are not interpreted as registered or integrity-verified file evidence.
- Attachment is audited and the reference persists with the approval request in SQLite.


## Requester/Uploader Ownership Hardening

- Workflow progression now requires each registered `evidence://` record to be uploaded by the same registered employee who is the approval requester, in addition to integrity-verified status and exact request binding.
- This check applies even when a reference is supplied through the legacy request-creation argument rather than the explicit attach operation; the explicit attachment method remains the normal path.


## Live Integrity Revalidation at Approval Gates

- When a registered `evidence://` record is attached, submitted, independently reviewed or presented for final Owner decision, the workflow re-reads its bytes through the configured content-store adapter and recomputes byte length and SHA-256.
- A stale `INTEGRITY_VERIFIED` metadata status is not trusted by itself. If content changed after the previous check, the record is updated to `INTEGRITY_FAILED`, an audit event is emitted, and the workflow transition is denied.
- If no content-store adapter/live verifier is configured, registered evidence cannot pass approval workflow gates. Legacy opaque external references retain their existing compatibility treatment.
- This is a live byte-integrity check only; it still does not establish authenticity, legal validity, malware absence or truth.


## Evidence Access Audit — Phase 1 Follow-up

- Trusted metadata inspection and integrity-verification entry points now emit distinct audit events for allowed and denied attempts, including missing-record lookups.
- Audit events identify the authenticated workforce employee and evidence record, preserve the resource scope where known, and do not include file bytes, credentials, tokens or external identity subjects.
- Integrity verification produces both an access-attempt event and the existing integrity-result event.
- This increment does not add a content-download endpoint or expand evidence visibility beyond the uploader and enrolled Owner.

## Retention and Disposition — Owner Decision Required

The current implementation deliberately has no automatic evidence expiry, deletion, archival duration or legal-hold policy. No retention period is inferred from the evidence type or linked business resource.

Before implementing retention automation, the Owner must approve:
- retention periods by evidence/resource category and the event from which each period is measured;
- legal, contractual, dispute and investigation hold rules, including who may place and release a hold;
- disposition authority, approval requirements, audit retention and treatment of evidence referenced by pending or completed approval workflows;
- whether disposition means logical inactivation, archival, cryptographic erasure or physical deletion, and the required proof of completion.

Until those decisions are approved, evidence metadata and audit history remain non-deletable through the application, and no scheduled purge or storage deletion workflow is provided. Production content storage must separately define immutability/versioning, backup expiry and recoverability controls. The in-memory adapter remains development/test only.



## Local Filesystem Adapter Hardening — Phase 1

- POSIX filesystem operations are anchored to an open root directory descriptor. Each intermediate path component is opened relative to its parent descriptor with `O_NOFOLLOW`; final content reads use `O_NOFOLLOW` and require a regular file.
- Writes use an unpredictable exclusive temporary file in the opened parent directory, mode `0600`, then publish with descriptor-relative hard-link creation that does not overwrite an existing key. Deletion uses descriptor-relative metadata inspection and unlink; it never follows a final symlink.
- The configured root and every traversed directory must be owned by the service user and private (no group/other permissions). Unsupported platforms lacking the required POSIX descriptor-relative primitives fail closed rather than silently using path-based operations.
- The root directory descriptor is pinned for the store lifetime and can be released with `close()` or a context manager.
- Security boundary: this protects against symlink/path-component substitution by principals that cannot modify the private service-owned directory tree. A process running as the same service OS user is inside the storage trust boundary and must not be treated as an untrusted attacker.
- This remains a local/reference adapter. It does not provide production object storage, encryption/key management, malware scanning, content-type detection, backup/restore, retention enforcement, or production monitoring. The hardening design and regression tests must be reviewed and pass together in the next integrated CI batch before claiming verified race resistance.

- Approval evidence binding and uploader ownership are checked from registry metadata before triggering a live content read. This avoids unnecessary storage access for a reference that is not eligible for the target request; eligible evidence is still re-read and re-hashed at every workflow gate.
- The configured root's ancestor chain must not contain a directory writable by untrusted users unless it has the POSIX sticky bit (as with a protected shared temporary directory); the root itself and every traversed child directory must remain service-owned and private.
- Integrity verification now records `INTEGRITY_FAILED` with an audit result when registered content is missing or the adapter refuses unsafe access (for example, a symlink target); transient unclassified I/O failures are not silently converted into a digest mismatch.
- The root's ancestors must already exist and pass the trust check before the store creates or opens the root; the adapter does not create a storage root beneath an unchecked writable ancestor.


## Resource-Scoped Object Store Contract — Reference Increment

- The evidence content-store port now exposes explicit scoped operations: put, get, delete and bounded list. Every application-service operation supplies a scope derived from the registered target resource (`resource_type:resource_id`).
- The in-memory adapter keys objects by both scope and opaque storage key. The filesystem reference adapter hashes the scope into a private namespace beneath the configured root; a storage key copied from another Business/resource scope cannot retrieve or delete the object.
- Object-list results include the opaque storage key, scope, byte count, SHA-256 and creation timestamp. The registry database remains the authoritative source for evidence identity, uploader, linked resource, declared media type, lifecycle state and audit history.
- Registration validates the storage adapter's returned byte count and digest against the submitted bytes before persisting the evidence record. Integrity verification reads only from the exact resource scope.
- Adapters declare capabilities for durability, encryption at rest, retention enforcement and signed download URLs. The service can fail closed when encryption or retention enforcement is required but unavailable.
- The in-memory and local filesystem reference adapters explicitly declare that they do **not** provide encryption at rest, retention enforcement or signed download URLs. The filesystem adapter is durable local storage only; it is not a production object-storage selection.
- No signed URL or direct object-download capability is added. The default remains application-mediated access through authenticated and audited Foundation entry points.
- Retention/disposition periods and legal-hold rules remain Owner decisions as described above. This increment does not invent retention periods or automate deletion.
- Production storage still requires a separately approved provider and controls for encryption/key custody, retention/immutability, malware scanning, backup/restore, monitoring and access policy.
