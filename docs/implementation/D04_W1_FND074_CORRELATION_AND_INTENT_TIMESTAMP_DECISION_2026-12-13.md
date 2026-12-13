# D04-W1-FND074-002 — Correlation reference bound and durable intent timestamp

**Date:** 2026-12-13  
**Authority:** D04 delegated records/data-minimization decision-surrogate  
**Status:** ACCEPT-WITH-BOUNDS — exact FND-074 correlation and timestamp fields only

## 1. Correlation reference

For FND-074 only, retain `correlation_id` as an opaque caller-supplied correlation reference subject to:
- UTF-8 encoded length from 1 through 128 bytes;
- no C0 control characters, DEL, NUL or embedded line breaks;
- no parsing, semantic interpretation, URL dereference, actor/scope authority or inference;
- no copying into `reason`, `provenance_refs` or any other audit field.

If the input is missing, empty, over-bound or contains prohibited controls, reject before durable intent creation. The exact original string is preserved byte-for-byte after UTF-8 decoding. The correlation reference is bound in the durable intent row so retries cannot silently substitute a different value.

## 2. Timestamp purpose

The durable `intent_created_at` is the single timestamp used by the CompanyProvisioningIntent, CompanyProvisioningRecord `created_at` and aggregate Foundation event `occurred_at`. It represents the beginning of the approved provisioning intent and remains stable across retries. It is not described as the time of legal formation, external launch or downstream activation.

## 3. Identity derivation and minimization

Reaffirm D04-W1-FND074-001: only `blueprint_id` and positive `blueprint_version` may enter the domain-separated deterministic identity preimage. The full SHA-256 digest output is a stable identifier, not anonymization. Raw Blueprint IDs, names, approval IDs, employee IDs and correlation values must not appear in the derived identifier or audit reason.

The audit `reason` remains empty. Structured Blueprint/approval references remain in their authoritative records and the source-owned intent record only.

## 4. Exclusions

This decision sets no general correlation grammar for other producers, no retention period, no legal hold/export policy, no production database migration and no witness requirement reduction. The D05 WITNESS_REQUIRED classification remains unchanged.
