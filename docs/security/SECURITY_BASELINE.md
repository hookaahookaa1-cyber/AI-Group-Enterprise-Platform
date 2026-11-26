# Security and Secrets Baseline

## Mandatory Rules

- Never commit API keys, access tokens, passwords, private keys, session cookies, or production credentials.
- Use environment variables or an approved secrets/configuration service when runtime implementation begins.
- Separate development, test, and production credentials and data.
- Apply least privilege, role-based access, business/tenant isolation, and separation of duties.
- Log sensitive administrative actions without logging secret values.
- Do not place personal or commercially confidential production data in test fixtures.
- Rotate and revoke exposed credentials immediately; record the incident and remediation.
- Do not enable paid plans, billing, subscriptions, or paid provider fallback without explicit Owner approval.

## Repository Hygiene

- Review staged changes before every commit.
- Keep local environment files out of version control.
- Use non-sensitive examples in `.env.example`; never include real values.
- Require review for changes to access control, secrets handling, approval rules, and tenant boundaries.

## Current Status

This document is a policy baseline only. No secrets manager, identity provider, production environment, or security control has yet been deployed or tested.


## Decision Workflow Separation of Duties — Implemented Development Control

- The decision preparer cannot perform the independent review of the same decision.
- The final approver must be distinct from both preparer and reviewer.
- Final approval/rejection remains Owner-reserved.
- A caller-supplied reviewer identity must match the acting principal; reviewer identity cannot be asserted on behalf of another principal through the application argument.
- A decision cannot reach final Owner approval until an independent reviewer has been recorded.
- Automated tests cover preparer self-review, preparer self-approval, reviewer self-approval, Owner acting as both reviewer and approver, and reviewer identity spoofing.
- These controls are enforced in the domain workflow, but the acting principal is still supplied as an application-level identifier. Production authentication, trusted principal derivation, session security and identity-provider integration remain unimplemented; therefore this is not yet a production identity boundary.
