"""D03-owned, source-specific authorization contract for bounded retrieval.

This module defines a pure domain contract only. It does not persist grants,
perform network access, or activate a fetcher. Consumers must obtain the grant
from an authorized D03 application-service operation before evaluating it.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Protocol
from urllib.parse import unquote, urlsplit

from group_foundation.models import Scope


class PolicyVerification(StrEnum):
    VERIFIED = "verified"
    UNKNOWN = "unknown"
    REJECTED = "rejected"


SOURCE_RETRIEVAL_AUTHORIZATION_CONTRACT_VERSION = 2


class RetrievalAuthorizationDisposition(StrEnum):
    AUTHORIZED = "authorized"
    DENIED = "denied"
    EXPIRED = "expired"
    REVOKED = "revoked"
    UNKNOWN = "unknown"





@dataclass(frozen=True, slots=True)
class SourcePolicyVerificationReceipt:
    """Trusted, source-version-bound result from the injected D03 policy verifier."""

    verification_ref: str
    verifier_id: str
    source_id: str
    source_version: int
    scope: Scope
    source_locator: str
    permitted_use: str
    retrieval_mode: str
    purpose: str
    terms_ref: str
    license_ref: str
    access_policy_ref: str
    robots_policy_ref: str
    terms_verification: PolicyVerification
    license_verification: PolicyVerification
    access_verification: PolicyVerification
    robots_verification: PolicyVerification
    terms_evidence_ref: str | None
    license_evidence_ref: str | None
    access_evidence_ref: str | None
    robots_evidence_ref: str | None
    verified_at: str
    expires_at: str

    def __post_init__(self) -> None:
        for field_name in (
            "verification_ref", "verifier_id", "source_id", "source_locator",
            "permitted_use", "retrieval_mode", "purpose", "terms_ref",
            "license_ref", "access_policy_ref", "robots_policy_ref",
            "verified_at", "expires_at",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        for field_name in (
            "terms_verification", "license_verification",
            "access_verification", "robots_verification",
        ):
            object.__setattr__(self, field_name, PolicyVerification(getattr(self, field_name)))
        for status_field, evidence_field in (
            ("terms_verification", "terms_evidence_ref"),
            ("license_verification", "license_evidence_ref"),
            ("access_verification", "access_evidence_ref"),
            ("robots_verification", "robots_evidence_ref"),
        ):
            evidence_ref = getattr(self, evidence_field)
            if evidence_ref is not None and (
                not isinstance(evidence_ref, str) or not evidence_ref.strip()
            ):
                raise ValueError(f"{evidence_field} must be a non-empty reference when supplied")
            if getattr(self, status_field) is PolicyVerification.VERIFIED and evidence_ref is None:
                raise ValueError(f"{evidence_field} is required for VERIFIED policy outcome")
        verified = _parse_utc(self.verified_at, "verified_at")
        expires = _parse_utc(self.expires_at, "expires_at")
        if expires <= verified:
            raise ValueError("policy verification receipt expiry must follow verification time")

    def matches(
        self, *, source_id: str, source_version: int, scope: Scope,
        source_locator: str, permitted_use: str, retrieval_mode: str,
        purpose: str, terms_ref: str, license_ref: str,
        access_policy_ref: str, robots_policy_ref: str, now: str,
    ) -> bool:
        expected = (
            source_id, source_version, scope, source_locator, permitted_use,
            retrieval_mode, purpose, terms_ref, license_ref,
            access_policy_ref, robots_policy_ref,
        )
        actual = (
            self.source_id, self.source_version, self.scope, self.source_locator,
            self.permitted_use, self.retrieval_mode, self.purpose, self.terms_ref,
            self.license_ref, self.access_policy_ref, self.robots_policy_ref,
        )
        if actual != expected:
            return False
        if any(status is not PolicyVerification.VERIFIED for status in (
            self.terms_verification, self.license_verification,
            self.access_verification, self.robots_verification,
        )):
            return False
        if not all((
            self.terms_evidence_ref, self.license_evidence_ref,
            self.access_evidence_ref, self.robots_evidence_ref,
        )):
            return False
        try:
            current = _parse_utc(now, "now")
            verified = _parse_utc(self.verified_at, "verified_at")
            expires = _parse_utc(self.expires_at, "expires_at")
        except (TypeError, ValueError, AttributeError):
            return False
        return verified <= current < expires


class SourcePolicyVerifier(Protocol):
    """Trusted D03 port; implementations must verify exact evidence, not reference presence."""

    def verify_source_policy(
        self, source_locator: str, *, source_id: str, source_version: int,
        scope: Scope, permitted_use: str, retrieval_mode: str, purpose: str,
        terms_ref: str, license_ref: str, access_policy_ref: str,
        robots_policy_ref: str, now: str,
    ) -> SourcePolicyVerificationReceipt:
        ...



@dataclass(frozen=True, slots=True)
class SourceRetrievalAuthorizationGrant:
    """Affirmative grant pinned to one D03 source version and exact scope."""

    grant_id: str
    source_id: str
    source_version: int
    scope: Scope
    origin: str
    path_prefix: str
    purpose: str
    permitted_use: str
    terms_verification: PolicyVerification
    license_verification: PolicyVerification
    access_verification: PolicyVerification
    robots_verification: PolicyVerification
    terms_ref: str
    license_ref: str
    access_policy_ref: str
    robots_policy_ref: str
    approval_ref: str
    approved_by: str
    approved_at: str
    effective_at: str
    expires_at: str
    revoked: bool = False
    contract_version: int = SOURCE_RETRIEVAL_AUTHORIZATION_CONTRACT_VERSION
    policy_verification_ref: str | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "grant_id", "source_id", "purpose", "permitted_use",
            "terms_ref", "license_ref", "access_policy_ref", "robots_policy_ref",
            "approval_ref", "approved_by", "approved_at", "effective_at", "expires_at",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} is required")
        if isinstance(self.source_version, bool) or not isinstance(self.source_version, int) or self.source_version < 1:
            raise ValueError("source_version must be a positive integer")
        if isinstance(self.contract_version, bool) or not isinstance(self.contract_version, int) or self.contract_version != SOURCE_RETRIEVAL_AUTHORIZATION_CONTRACT_VERSION:
            raise ValueError("unsupported retrieval authorization contract version")
        if not isinstance(self.scope, Scope):
            raise ValueError("exact Foundation scope is required")
        if not isinstance(self.revoked, bool):
            raise ValueError("revoked must be boolean")
        if self.policy_verification_ref is not None and (
            not isinstance(self.policy_verification_ref, str) or not self.policy_verification_ref.strip()
        ):
            raise ValueError("policy_verification_ref must be a non-empty reference when supplied")
        for field_name in (
            "terms_verification", "license_verification",
            "access_verification", "robots_verification",
        ):
            object.__setattr__(self, field_name, PolicyVerification(getattr(self, field_name)))
        parsed_origin = _parse_origin(self.origin)
        if parsed_origin is None:
            raise ValueError("origin must be an exact HTTPS origin without credentials, path, query or fragment")
        if (
            not isinstance(self.path_prefix, str) or not self.path_prefix.startswith("/")
            or self.path_prefix.startswith("//") or "?" in self.path_prefix
            or "#" in self.path_prefix or "\\" in self.path_prefix
            or any(ord(char) < 32 or ord(char) == 127 for char in self.path_prefix)
            or any(token in self.path_prefix.lower() for token in ("%2f", "%5c", "%2e"))
        ):
            raise ValueError("path_prefix must be a normalized absolute origin-relative path")
        if any(part in {".", ".."} for part in self.path_prefix.split("/")):
            raise ValueError("path_prefix cannot contain dot segments")
        for field_name in ("approved_at", "effective_at", "expires_at"):
            _parse_utc(getattr(self, field_name), field_name)
        approved_at = _parse_utc(self.approved_at, "approved_at")
        effective_at = _parse_utc(self.effective_at, "effective_at")
        expires_at = _parse_utc(self.expires_at, "expires_at")
        if approved_at > effective_at:
            raise ValueError("approval cannot occur after the grant becomes effective")
        if expires_at <= effective_at:
            raise ValueError("expires_at must be later than effective_at")


def _parse_utc(value: str, field_name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp")
    return parsed


def _parse_origin(value: str):
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
        ):
            return None
        port = parsed.port
        if port not in (None, 443):
            return None
        host = parsed.hostname.encode("idna").decode("ascii").lower()
        if "*" in host:
            return None
        return ("https", host, 443)
    except (UnicodeError, ValueError):
        return None



def _normalized_retrieval_path(path: str) -> str | None:
    """Decode safe path escapes once and reject traversal/encoded separators.

    The authorization prefix is enforced by the origin server, which may
    interpret percent-encoded path bytes differently from the raw URL string.
    Compare one decoded representation and reject ambiguous/double-encoded
    paths before an authorization can be granted.
    """
    if not isinstance(path, str) or not path.startswith("/") or "\\" in path:
        return None
    try:
        decoded = unquote(path, errors="strict")
    except (UnicodeDecodeError, ValueError):
        return None
    if (
        "\\" in decoded
        or "%" in decoded
        or any(ord(char) < 32 or ord(char) == 127 for char in decoded)
        or decoded.count("/") != path.count("/")
        or any(segment in {".", ".."} for segment in decoded.split("/"))
    ):
        return None
    return decoded


def evaluate_source_retrieval_authorization(
    grant: SourceRetrievalAuthorizationGrant,
    *,
    source_id: str,
    source_version: int,
    scope: Scope,
    purpose: str,
    request_url: str,
    now: str,
) -> RetrievalAuthorizationDisposition:
    """Evaluate exact grant binding; never infer permission from source approval."""
    if not isinstance(grant, SourceRetrievalAuthorizationGrant):
        raise TypeError("D03 source retrieval authorization grant is required")
    if not isinstance(scope, Scope):
        return RetrievalAuthorizationDisposition.DENIED
    if (
        not isinstance(source_id, str) or not source_id
        or isinstance(source_version, bool) or not isinstance(source_version, int)
        or source_version < 1 or not isinstance(purpose, str) or not purpose.strip()
        or source_id != grant.source_id or source_version != grant.source_version
        or scope != grant.scope or purpose != grant.purpose
    ):
        return RetrievalAuthorizationDisposition.DENIED
    if grant.revoked:
        return RetrievalAuthorizationDisposition.REVOKED
    if not grant.policy_verification_ref:
        return RetrievalAuthorizationDisposition.UNKNOWN
    try:
        current = _parse_utc(now, "now")
    except (ValueError, TypeError, AttributeError):
        return RetrievalAuthorizationDisposition.UNKNOWN
    effective = _parse_utc(grant.effective_at, "effective_at")
    expires = _parse_utc(grant.expires_at, "expires_at")
    if current < effective:
        return RetrievalAuthorizationDisposition.DENIED
    if current >= expires:
        return RetrievalAuthorizationDisposition.EXPIRED
    checks = (
        grant.terms_verification, grant.license_verification,
        grant.access_verification, grant.robots_verification,
    )
    if any(check is PolicyVerification.REJECTED for check in checks):
        return RetrievalAuthorizationDisposition.DENIED
    if any(check is not PolicyVerification.VERIFIED for check in checks):
        return RetrievalAuthorizationDisposition.UNKNOWN
    allowed_origin = _parse_origin(grant.origin)
    try:
        if not isinstance(request_url, str) or any(ord(char) < 32 or ord(char) == 127 for char in request_url):
            return RetrievalAuthorizationDisposition.DENIED
        parsed_url = urlsplit(request_url)
        if (
            parsed_url.scheme != "https" or not parsed_url.hostname
            or parsed_url.username is not None or parsed_url.password is not None
            or parsed_url.port not in (None, 443)
        ):
            return RetrievalAuthorizationDisposition.DENIED
        requested_host = parsed_url.hostname.encode("idna").decode("ascii").lower()
        requested = ("https", requested_host, parsed_url.port or 443)
    except (UnicodeError, ValueError):
        return RetrievalAuthorizationDisposition.DENIED
    if allowed_origin is None:
        return RetrievalAuthorizationDisposition.DENIED
    path = _normalized_retrieval_path(parsed_url.path or "/")
    prefix = _normalized_retrieval_path(grant.path_prefix)
    if path is None or prefix is None or requested != allowed_origin:
        return RetrievalAuthorizationDisposition.DENIED
    prefix_base = prefix.rstrip("/")
    if not (path == prefix_base or path.startswith(prefix_base + "/")):
        return RetrievalAuthorizationDisposition.DENIED
    if parsed_url.query or parsed_url.fragment:
        return RetrievalAuthorizationDisposition.DENIED
    return RetrievalAuthorizationDisposition.AUTHORIZED
