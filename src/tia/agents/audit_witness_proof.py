"""TIA EC-08 proof primitives; no Group Tool witness records or trust stores.

This module implements the selected provider-neutral reference profile only:
RFC 8785 JCS, SHA-256 domain-separated digests and Ed25519 signatures. It
never provisions or stores private keys and does not establish production trust.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from enum import Enum
from typing import Any


class TIAProofDomain(str, Enum):
    MANIFEST = "TIA-EC08/AUDIT-WITNESS/MANIFEST/v1"
    PAGE = "TIA-EC08/AUDIT-WITNESS/PAGE/v1"
    RECEIPT = "TIA-EC08/AUDIT-WITNESS/RECEIPT/v1"
    CHECKPOINT = "TIA-EC08/AUDIT-WITNESS/CHECKPOINT/v1"
    EPOCH_TRANSITION = "TIA-EC08/AUDIT-WITNESS/EPOCH-TRANSITION/v1"
    KEY_DELEGATION = "TIA-EC08/AUDIT-WITNESS/KEY-DELEGATION/v1"
    KEY_REVOCATION = "TIA-EC08/AUDIT-WITNESS/KEY-REVOCATION/v1"
    KEY_ID = "TIA-EC08/AUDIT-WITNESS/KEY-ID/v1"


class TIAProofCanonicalizationError(ValueError):
    """Input is not accepted RFC 8785/I-JSON proof content."""


class TIAProofVerificationError(ValueError):
    """A TIA proof signature or verification input is invalid."""


class TIAProofDependencyError(RuntimeError):
    """Optional TIA proof dependencies are not installed."""


_MAX_SAFE_INTEGER = (1 << 53) - 1


def _normalise(value: Any, path: str = "$") -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
            raise TIAProofCanonicalizationError(f"{path} contains an unpaired surrogate")
        return value
    if isinstance(value, int):
        if abs(value) > _MAX_SAFE_INTEGER:
            raise TIAProofCanonicalizationError(f"{path} integer is outside the I-JSON safe range")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise TIAProofCanonicalizationError(f"{path} contains a non-finite number")
        return value
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TIAProofCanonicalizationError(f"{path} contains a non-string object key")
            _normalise(key, f"{path}.<key>")
            result[key] = _normalise(item, f"{path}.{key}")
        return result
    if isinstance(value, list):
        return [_normalise(item, f"{path}[{index}]") for index, item in enumerate(value)]
    raise TIAProofCanonicalizationError(
        f"{path} contains unsupported JSON value type {type(value).__name__}"
    )


def canonicalize_record(record: Mapping[str, Any]) -> bytes:
    if not isinstance(record, Mapping):
        raise TIAProofCanonicalizationError("proof record must be a JSON object")
    normalized = _normalise(record)
    try:
        import rfc8785
    except ImportError as exc:
        raise TIAProofDependencyError("install the 'audit-proof' extra for RFC 8785 support") from exc
    try:
        return rfc8785.dumps(normalized)
    except Exception as exc:
        raise TIAProofCanonicalizationError("record cannot be canonicalized as RFC 8785 JCS") from exc


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise TIAProofCanonicalizationError(f"duplicate JSON object member: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise TIAProofCanonicalizationError(f"non-JSON numeric constant is not permitted: {value}")


def canonicalize_json(raw: bytes | str) -> bytes:
    try:
        source = raw.decode("utf-8", errors="strict") if isinstance(raw, bytes) else raw
        if not isinstance(source, str):
            raise TypeError("JSON input must be UTF-8 bytes or text")
        parsed = json.loads(
            source, object_pairs_hook=_unique_object, parse_constant=_reject_constant,
        )
    except TIAProofCanonicalizationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise TIAProofCanonicalizationError("proof JSON is not valid strict UTF-8 JSON") from exc
    if not isinstance(parsed, Mapping):
        raise TIAProofCanonicalizationError("proof JSON top level must be an object")
    return canonicalize_record(parsed)


def domain_separated_message(record: Mapping[str, Any], domain: TIAProofDomain) -> bytes:
    if not isinstance(domain, TIAProofDomain):
        raise TIAProofCanonicalizationError("domain must be a fixed TIAProofDomain value")
    return domain.value.encode("ascii") + b"\\x00" + canonicalize_record(record)


def sha256_digest(record: Mapping[str, Any], domain: TIAProofDomain) -> bytes:
    return hashlib.sha256(domain_separated_message(record, domain)).digest()


def sign_record(private_key: object, record: Mapping[str, Any], domain: TIAProofDomain) -> bytes:
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    except ImportError as exc:
        raise TIAProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private_key must be an Ed25519PrivateKey")
    return private_key.sign(domain_separated_message(record, domain))


def verify_record(
    public_key: object, record: Mapping[str, Any], signature: bytes,
    domain: TIAProofDomain,
) -> None:
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError as exc:
        raise TIAProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be an Ed25519PublicKey")
    if not isinstance(signature, bytes) or len(signature) != 64:
        raise TIAProofVerificationError("Ed25519 signature must contain exactly 64 bytes")
    try:
        public_key.verify(signature, domain_separated_message(record, domain))
    except InvalidSignature as exc:
        raise TIAProofVerificationError("Ed25519 proof signature is invalid") from exc


def ed25519_key_id(public_key: object) -> str:
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    except ImportError as exc:
        raise TIAProofDependencyError("install the 'audit-proof' extra for Ed25519 support") from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be an Ed25519PublicKey")
    raw = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    prefix = TIAProofDomain.KEY_ID.value.encode("ascii") + b"\\x00"
    return "ed25519-sha256:" + hashlib.sha256(prefix + raw).hexdigest()
