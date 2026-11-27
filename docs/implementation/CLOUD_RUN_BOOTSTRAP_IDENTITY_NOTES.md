# Cloud Run Bootstrap Identity Verification Boundary

**Status:** Reference adapter implemented; not deployed  
**Scope:** Initial Cloud Run runtime integration for AI Group

## Purpose

Cloud Run's Google-signed service identity ID token is accepted only as proof of which registered workload is calling the internal workload-credential exchange boundary. It is not an AI Group identity, does not identify an employee/agent by itself, and grants no business capability.

## Implemented reference adapter

`group_foundation.cloud_run_identity.CloudRunIdentityTokenVerifier`:
- delegates signature, issuer, audience and expiry verification to google-auth's general-purpose `google.oauth2.id_token.verify_token`;
- requires the exact configured audience and a non-empty Google service-account subject;
- canonicalizes the two accepted Google issuer spellings;
- validates integer `iat`/`exp` and optional integer `nbf`;
- derives a SHA-256 replay identifier from the token instead of persisting bearer material;
- normalizes verification failures without exposing token or library details.

The verifier is injected through a callable in deterministic unit tests; production verification uses google-auth and its normal certificate retrieval path.

## Required next exchange service

The exchange service is not implemented by this adapter. It must:
1. validate the Google token with this verifier and consume its digest once in a durable, atomic replay store;
2. resolve the exact Google `sub` plus issuer to an Owner-provisioned, active workload registration (never trust an email, request field or caller-supplied agent ID);
3. verify the registered mapping to one Foundation virtual-agent principal, employee, active role assignment and permitted Group/Company/Business scope;
4. issue a separate internal credential signed by a pluggable key/signing adapter, with a unique ID, exact internal issuer/audience, and a 10–15 minute lifetime bounded by Foundation policy;
5. ensure the internal credential is then checked by the existing replay-protected WorkloadIdentityBoundary and Foundation authorizer for each tool call;
6. audit success/denial with correlation and workload registration IDs, never bearer tokens or raw credentials.

The internal signing key must be held by a separately approved secret/key-management adapter. No private key, service account key, production issuer, Google Cloud resource or paid service is introduced here.

## Explicit limitations

This is a tested verification adapter only. There is no HTTP exchange endpoint, durable production workload-registration store, internal token signer, key management, Cloud Run service, metadata-server token acquisition, deployment or live agent identity provisioning. The local SQLite/in-memory replay stores remain reference adapters.
