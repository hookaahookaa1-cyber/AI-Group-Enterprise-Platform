# W1 D05 — reproducible AST audit producer census

**Date:** 2026-12-12  
**Issue:** #1415  
**Status:** implementation candidate; exact-head CI pending.

## Scope

The utility scans Python files under src/ using the standard-library AST parser. It reports:

1. Foundation AuditEvent constructor expressions, including direct imports, imported aliases and qualified module attributes.
2. Enclosing class/callable, source line and exact keyword-expression text.
3. Callables containing Foundation AuditEvent constructors and statically identifiable caller candidates.
4. Non-Foundation *AuditEvent constructors separately from the Foundation count.
5. Audit-like method-call candidates and audit/witness type/port declarations separately from constructor counts.
6. Parse errors and total scanned files.

A dedicated GitHub Actions workflow runs fixture tests, generates a JSON artifact and publishes a compact count summary.

## Interpretation rules

- The 77 historical direct-constructor inventory is not assumed to be complete; the scanner result is measured against the current source tree.
- Caller fan-in uses static name/containing-class evidence and is labelled as a candidate. Dynamic dispatch, decorators, aliases, dependency injection and runtime composition can remain unresolved.
- Keyword expressions are source text, not evaluated values.
- Static source presence is not proof of runtime reachability, production composition, D05 policy eligibility, D02 identity/actor/scope/transaction/ack conformance, or witness eligibility.
- Group Tool witness events, SecretAccessAuditEvent, TaskOutputAuditSink and other non-Foundation sources/ports remain separate from Foundation AuditEvent counts.
- No event schema, API, permissions, runtime behavior, source migration, bridge, reconciler, retention rule, provider or production wiring is changed.

## Next use

D05 should reconcile each observed constructor and helper-caller candidate with its row-level event-class disposition. D02 must map source identity, actor, exact scope, transaction ownership and acknowledgement semantics per producer family. Unresolved or dynamic paths remain UNKNOWN/NOT PROVABLE; the census alone cannot close W1.
