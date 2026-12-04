# Current-Main Evidence Refresh and Copilot Review Invocation Record

**Inspection date:** 2026-12-04  
**Current main:** `3d794d957b8d8b5f4cd3ea36df813e7dcd742a6f`  
**Prior draft PR:** #899  
**Status:** EVIDENCE REFRESH / REVIEW INVOCATION NOT PROVEN

## 1. Baseline refresh

The current `main` ref advanced to `3d794d957b8d8b5f4cd3ea36df813e7dcd742a6f` after Activity Ledger commits. The code observations below were rechecked against the current main tree; the most recent change to main is an Activity Ledger issue-comment event.

## 2. Revalidated EC-05 observations

| Current source | Revalidated behavior | Required disposition |
|---|---|---|
| `src/group_foundation/application.py:550-565` | `register_evidence_as` derives the trusted employee identity and calls `EvidenceRegistryService.register`; no exact target-scope `require_scope` call is present in this facade path. | Exact-scope registration authorization remains a runtime blocker. |
| `src/group_foundation/application.py:568-624` | Metadata read and integrity verification still use uploader-or-enrolled-Owner checks. The verification path appends an `allowed` access event before calling `verify_integrity`. | Separate read/verify permissions and authorization/operation-result evidence are still needed. |
| `src/group_foundation/evidence.py:182-239` | Content object is written before the repository metadata/audit transaction. The code attempts compensating deletion if that transaction fails and preserves the primary exception if compensation also fails. | Compensation improves cleanup but does not make cross-store writes atomic or provide durable intent, typed acknowledgement, same-operation status resolution, or a proven UNKNOWN lifecycle. |
| `src/group_foundation/scoped_access.py:120-152` | `require_scope` appends denial audit before raising not-found/access-denied. | Audit append failure can replace the intended denial unless the failure is explicitly handled. |
| `src/group_foundation/repository.py:423-435` | `list_audit_events` filters in-memory events and sorts by `occurred_at`. | No pinned snapshot/high-water/count/cursor/terminal completeness proof is established by this method. |

## 3. Revalidated EC-12 observations

| Current source | Revalidated behavior | Required disposition |
|---|---|---|
| `src/group_foundation/secrets.py:243-260` | Secret authorization denial is written to the Secret audit sink before `AccessDeniedError` is raised. | A sink exception may replace the intended denial. |
| `src/group_foundation/secrets.py:262-301` | Write, activate, retrieve, list and retire operations call the store/provider and then record their audit result. | No durable intent-before-effect, typed append receipt, or operation-status resolution is implemented in this service path. |
| `src/group_foundation/application.py` + TIA secret gateway | Foundation/TIA rejections may occur before SecretAccessService. | Preserve upstream event provenance; never fabricate SecretAccessAuditEvent for pre-service denials. |

## 4. Existing test evidence and its limits

The current repository contains `tests/test_evidence_registry.py` and related evidence-store tests. Existing coverage includes resource-scope object isolation, metadata/content behavior, integrity checks and compensating cleanup. The repository history also records a cancellation-like regression test for compensation after metadata/audit Unit-of-Work failure.

This evidence does **not** establish:
- exact Group/Company/Business authorization at the `register_evidence_as` facade;
- distinct read vs integrity-verify permissions;
- lost content-store acknowledgement and same-operation resolution;
- durable intent and typed COMMITTED/REJECTED/UNKNOWN append semantics;
- denial preservation when Foundation or Secret audit append fails;
- authenticated, snapshot-pinned audit-history completeness.

Existing Secret Access tests establish selected reference behaviors and source separation, but do not prove the proposed full failure protocol or production durability. Tests are not considered executed for the present draft unless an exact-head run is attached.

## 5. CI configuration observation

`.github/workflows/phase1-tests.yml` skips the `enterprise-batch-tests` job for draft pull requests. `.github/workflows/tia-agent-tests.yml` also skips its job while a PR is draft and is path-filtered to TIA agent/runtime paths. Therefore a documentation-only draft PR does not provide a passing runtime conformance result. Any future implementation PR must be non-draft for the configured checks to run, and must be tested on its exact head before merge review.

## 6. Copilot code-review invocation attempt and tool boundary

GitHub's official documentation specifies a dedicated endpoint:

`POST /repos/{owner}/{repo}/pulls/{pull_number}/copilot-code-review`

with an optional `review_effort` such as `balanced`. A successful request returns HTTP 201 and state `PENDING`. See:
- https://docs.github.com/en/rest/pulls/copilot-code-review#request-a-copilot-code-review-for-a-pull-request
- https://docs.github.com/en/copilot/how-tos/copilot-on-github/use-copilot-agents/copilot-code-review

The connected GitHub toolset available in this execution exposes repository reads and standard PR reviewer requests, but no action for this dedicated Copilot endpoint and no generic authenticated POST/HTTP action. A standard `request_pull_request_reviewers` attempt with the Copilot bot identity did not create a pending review request; a subsequent GET of requested reviewers returned an empty list and the PR reviews list remained empty.

**Result:** Copilot code review has NOT been successfully invoked. No review has been received. This is a tooling limitation, not evidence that the repository is ineligible or that Copilot is unavailable to the Owner.

To invoke it when the dedicated endpoint is available, request a Copilot review on the PR through GitHub's Reviewers panel (Copilot → Request), or use the documented GitHub CLI flow `gh pr edit 899 --add-reviewer @copilot`. Do not treat the standard reviewer request attempt as success.

## 7. Current disposition

- EC-05 runtime exact-scope authorization: OPEN / BLOCKING.
- EC-05 cross-store intent/acknowledgement: OPEN / BLOCKING.
- EC-05 audit-history completeness: NOT PROVEN.
- EC-12 denial-preserving audit failure: OPEN / BLOCKING.
- EC-12 intent-before-effect/idempotency/status resolution: OPEN / BLOCKING.
- D01, D04, Architecture/Security bounded reviews: PENDING.
- Software-based independent challenge: NOT INVOKED.
- Formal AD-040: NOT ASSIGNED / NOT STARTED.
- Production readiness: NOT PROVEN; all three mandatory production gates remain open.

No runtime code, schema, permissions, provider selection, retention rule, credential change, merge, or production action is included in this refresh.
