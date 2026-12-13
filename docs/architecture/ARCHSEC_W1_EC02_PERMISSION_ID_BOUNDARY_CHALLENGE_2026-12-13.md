# ARCHSEC-W1-EC02-001 — Internal challenge of permission-ID input and audit minimization boundary

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — bounded design challenge only  
**Authority:** Internal Architecture/Security decision-surrogate; not independent assurance or certification.  
**Related:** D04-W1-EC02-002; D02-W1-EC02-001; FND-003–011; FND-028–029.

## 1. Challenge determination

The D04 grammar is sufficiently broad for the exact identifier forms evidenced in the reviewed source/fixture material while preventing unbounded, Unicode-confusable, whitespace-bearing and delimiter-injected permission strings from entering the dynamic authorization action field.

The 128-byte cap is an application contract bound, not evidence of a database column limit or an exhaustive production permission inventory. Existing permission IDs are preserved byte-for-byte; no normalization or truncation is permitted.

## 2. Required implementation conditions

1. Use one shared validator in all listed boundaries; do not duplicate regex variants.
2. Validate before constructing any FND-003–011 or FND-028–029 AuditEvent, including the target-Business-not-found branch.
3. Validate permission-catalogue creation and transition plus role-permission/individual-grant operations, so invalid values cannot enter through Owner workflows.
4. Malformed permission input returns a bounded validation error; it must not be recorded as an authorization denial and must not echo the rejected value in logs or exceptions.
5. Replace FND-005–011 event IDs that interpolate actor/permission/Business values with opaque generated IDs. Preserve exact validated permission in action and exact scope/resource fields.
6. Do not change D05 class membership, exact allowed action policy, permission grants, Owner-reserved classification or live catalogue state.
7. No database DDL change in this increment; if later required, perform a read-only legacy-data preflight and separate migration decision.
8. Add positive/negative tests for exact known identifiers, 128/129-byte boundary, case-preserving mixed-case examples, Unicode, whitespace, repeated/leading/trailing separators, and no audit append on malformed input.

## 3. Residual gaps

The change does not resolve dynamic caller completeness, production catalogue state, concrete injected authorizer binding, raw actor compatibility paths, typed append receipt, stable retry identity, read-back completeness, transaction recovery or independent witness. It is not a D02 cross-domain acceptance and does not close the 11 UNKNOWN D05 rows.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
