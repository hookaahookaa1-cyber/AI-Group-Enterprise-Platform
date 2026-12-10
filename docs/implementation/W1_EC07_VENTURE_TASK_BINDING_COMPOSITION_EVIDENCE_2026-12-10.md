# W1 EC-07 Venture Task Binding — Composition Evidence

**Date:** 2026-12-10  
**Purpose:** Record a bounded implementation/composition finding for the approved EC-07 venture task-binding action family.  
**Status:** Evidence note only; no production wiring or activation.

## Finding

The repository contains:
- `VentureTaskPackageBindingApplicationService` with Foundation-authorized create/review/read/list operations and shared-connection enforcement.
- HTTP route registration in `src/ai_group_api/venture_task_bindings.py`.
- Conditional route registration in `src/ai_group_api/app.py`, only when a non-null `venture_task_binding_service` is injected.
- A module-level `app = create_app()` call using default arguments, which does not inject that service.
- Tests that explicitly construct the service and pass it to `create_app`; the API test also verifies that the default `create_app()` route set excludes the venture-task-binding collection route.

A bounded repository-wide search for `VentureTaskPackageBindingApplicationService(` found constructor call sites in tests, not an application/runtime composition root. A search for `venture_task_binding_service=` found the API factory declaration and test call sites, but no production caller in the searched default-branch results.

## What this establishes

1. Service and route implementation exist.
2. Route registration is opt-in and depends on injected service composition.
3. The default module-level API app does not register venture-task-binding routes.
4. The inspected tests prove a test composition path, not a production composition path.

## What this does not establish

- It does not prove which ASGI target, if any, is deployed or whether a separate deployment composition injects the service outside the searched call sites.
- It does not prove production database, catalog provider, authority resolver, permission-map, or identity configuration.
- It does not authorize wiring, deployment, task creation, assignment, dispatch, execution, or any external/financial commitment.
- It does not change D05-W1-EC07-001 or accept D02.

## Required evidence to close this integration gap

Identify the actual application entrypoint used by the intended runtime, then trace the complete composition of:
- FoundationApplication and its repository/connection;
- venture plan and binding repositories sharing the same connection;
- authoritative catalog provider and package snapshot resolver;
- active preparer and independent reviewer resolver;
- exact create/read/review permission references;
- API route registration and deployment target.

Any production wiring or activation remains subject to the project's existing approval boundaries. W1 remains open and blocks W2.
