"""Provider-neutral cryptographic primitives for Audit Witness History-Proof.

These helpers implement the selected reference-conformance profile only. The
separate audit_witness_history module builds manifest/page/receipt validation on
top of them. They do not manage keys, establish trust roots, persist checkpoints,
or connect to a production witness/recovery provider.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from enum import Enum
from typing import Any


class ProofDomain(str, Enum):
    MANIFEST = "AI-GROUP/AUDIT-WITNESS/MANIFEST/v1"
    PAGE = "AI-GROUP/AUDIT-WITNESS/PAGE/v1"
    RECEIPT = "AI-GROUP/AUDIT-WITNESS/RECEIPT/v1"
    CHECKPOINT = "AI-GROUP/AUDIT-WITNESS/CHECKPOINT/v1"
    EPOCH_TRANSITION = "AI-GROUP/AUDIT-WITNESS/EPOCH-TRANSITION/v1"
    KEY_DELEGATION = "AI-GROUP/AUDIT-WITNESS/KEY-DELEGATION/v1"
    KEY_REVOCATION = "AI-GROUP/AUDIT-WITNESS/KEY-REVOCATION/v1"
    KEY_ID = "AI-GROUP/AUDIT-WITNESS/KEY-ID/v1"
    RECOVERY_RECORD = "AI-GROUP/AUDIT-RECOVERY/RECORD/v1"
    RECOVERY_MANIFEST = "AI-GROUP/AUDIT-RECOVERY/MANIFEST/v1"
    RECOVERY_WRITE_RECEIPT = "AI-GROUP/AUDIT-RECOVERY/WRITE-RECEIPT/v1"
    RECOVERY_WRITE_IDEMPOTENCY = "AI-GROUP/AUDIT-RECOVERY/WRITE-IDEMPOTENCY/v1"
    RECOVERY_CHECKPOINT = "AI-GROUP/AUDIT-RECOVERY/CHECKPOINT/v1"


class ProofCanonicalizationError(ValueError):
    """Input is not an accepted RFC 8785/I-JSON proof record."""


class ProofVerificationError(ValueError):
    """A proof signature or verification input is invalid."""


class ProofDependencyError(RuntimeError):
    """The optional audit-proof dependencies are not installed."""


_MAX_SAFE_INTEGER = (1 << 53) - 1


def _normalise_json_value(value: Any, path: str = "$") -> Any:
    """Reject Python-only or non-I-JSON values before handing data to JCS."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise ProofCanonicalizationError(f"{path} contains an unpaired surrogate")
        return value
    if isinstance(value, int):
        if abs(value) > _MAX_SAFE_INTEGER:
            raise ProofCanonicalizationError(f"{path} integer is outside the I-JSON safe range")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ProofCanonicalizationError(f"{path} contains a non-finite number")
        return value
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ProofCanonicalizationError(f"{path} contains a non-string object key")
            _normalise_json_value(key, f"{path}.<key>")
            result[key] = _normalise_json_value(item, f"{path}.{key}")
        return result
    if isinstance(value, list):
        return [_normalise_json_value(item, f"{path}[{index}]") for index, item in enumerate(value)]
    raise ProofCanonicalizationError(f"{path} contains unsupported JSON value type {type(value).__name__}")


def canonicalize_record(record: Mapping[str, Any]) -> bytes:
    """Return RFC 8785 canonical UTF-8 bytes for one proof object."""
    if not isinstance(record, Mapping):
        raise ProofCanonicalizationError("proof record must be a JSON object")
    normalised = _normalise_json_value(record)
    try:
        import rfc8785
    except ImportError as exc:  # pragma: no cover - depends on installation extra
        raise ProofDependencyError("install the 'audit-proof' extra for RFC 8785 support") from exc
    try:
        return rfc8785.dumps(normalised)
    except Exception as exc:
        raise ProofCanonicalizationError("proof record cannot be canonicalized as RFC 8785 JCS") from exc


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProofCanonicalizationError(f"duplicate JSON object member: {key}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ProofCanonicalizationError(f"non-JSON numeric constant is not permitted: {value}")


def canonicalize_json(raw: bytes | str) -> bytes:
    """Strictly parse JSON (including duplicate-member rejection), then JCS it."""
    try:
        source = raw.decode("utf-8", errors="strict") if isinstance(raw, bytes) else raw
        if not isinstance(source, str):
            raise TypeError("JSON input must be UTF-8 bytes or text")
        parsed = json.loads(
            source,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_json_constant,
        )
    except ProofCanonicalizationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise ProofCanonicalizationError("proof JSON is not valid strict UTF-8 JSON") from exc
    if not isinstance(parsed, Mapping):
        raise ProofCanonicalizationError("proof JSON top level must be an object")
    return canonicalize_record(parsed)


def domain_separated_message(record: Mapping[str, Any], domain: ProofDomain) -> bytes:
    """Build the exact v1 signature/hash preimage for a fixed proof domain."""
    if not isinstance(domain, ProofDomain):
        raise ProofCanonicalizationError("proof domain must be a fixed ProofDomain value")
    return domain.value.encode("ascii") + b"\x00" + canonicalize_record(record)


def sha256_digest(record: Mapping[str, Any], domain: ProofDomain) -> bytes:
    """Return a raw SHA-256 digest over the fixed domain label and JCS bytes."""
    return hashlib.sha256(domain_separated_message(record, domain)).digest()


def sign_record(private_key: object, record: Mapping[str, Any], domain: ProofDomain) -> bytes:
    """Sign a domain-separated JCS record with an injected Ed25519 private key."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:  # pragma: no cover - depends on installation extra
        raise ProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private_key must be an Ed25519PrivateKey")
    return private_key.sign(domain_separated_message(record, domain))


def verify_record(
    public_key: object,
    record: Mapping[str, Any],
    signature: bytes,
    domain: ProofDomain,
) -> None:
    """Verify an Ed25519 signature; invalid evidence always raises."""
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:  # pragma: no cover - depends on installation extra
        raise ProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be an Ed25519PublicKey")
    if not isinstance(signature, bytes) or len(signature) != 64:
        raise ProofVerificationError("Ed25519 signature must contain exactly 64 bytes")
    try:
        public_key.verify(signature, domain_separated_message(record, domain))
    except InvalidSignature as exc:
        raise ProofVerificationError("Ed25519 proof signature is invalid") from exc


def ed25519_key_id(public_key: object) -> str:
    """Return a stable domain-separated identifier for an Ed25519 public key."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    except ImportError as exc:  # pragma: no cover - depends on installation extra
        raise ProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be an Ed25519PublicKey")
    raw = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    prefix = ProofDomain.KEY_ID.value.encode("ascii") + b"\\x00"
    return "ed25519-sha256:" + hashlib.sha256(prefix + raw).hexdigest()
