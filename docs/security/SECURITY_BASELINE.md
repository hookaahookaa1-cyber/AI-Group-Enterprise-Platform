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
