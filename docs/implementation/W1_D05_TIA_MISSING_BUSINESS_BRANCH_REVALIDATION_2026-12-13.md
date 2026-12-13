# W1 D05 — TIA missing-Business branch revalidation

**Date:** 2026-12-13  
**Status:** BOUNDED SOURCE + REGRESSION EVIDENCE — no D05 row closure  
**PR:** #1450

## Finding

Current `TIAApplication._authorize_business` checks the registered Business map. If absent, it raises `TIAAuthorizationError("Business scope is not available")` before invoking `_authorize`. It does not call `FoundationApplication.check_business_access_as`, `AccessController.require`, or append a Foundation audit event. If the Business exists, the helper constructs the exact Group/Company/Business Scope and delegates through `FoundationApplication.check_scope_access_as` to the scoped authorization producer.

## Test

The new test installs a failing sentinel on `FoundationApplication.check_business_access_as`, calls the missing-Business branch, asserts the fixed TIA authorization error and verifies that the Foundation audit event collection is unchanged.

## Reconciliation

The prior D05 notes incorrectly attributed the 16 TIA `_authorize_business` expressions to FND-003 on a missing-Business branch. That attribution is withdrawn. The 23 TIA `_authorize` / `_authorize_business` expressions across 17 exact permission IDs remain a bounded caller subset for FND-028/029 only on the existing-Business branch. The 16 helper expressions are not FND-003 producers.

This does not close FND-003 or FND-028/029 globally. Other source callers, complete public/runtime composition, authoritative ACTIVE permission catalogue state, all actor/scope paths and D02 append/read-back/recovery evidence remain open. No permission, schema, production composition or phase gate changes.
