"""Provider-neutral contract tests for internal workload credential key lifecycle.

All cryptography and key material in this module are deterministic test fakes.
These tests specify adapter behavior; they do not implement or validate a
production signer, KMS/HSM integration, key storage, or key distribution.
"""
import base64
import hashlib
import hmac
import json
import unittest
from dataclasses import dataclass
from uuid import uuid4


class CredentialRejected(Exception):
    pass


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


@dataclass
class FakeKey:
    secret: bytes
    state: str  # active | verify_only | revoked


class FakeKeyRing:
    """Test-only HMAC key ring used to exercise the adapter contract."""

    def __init__(self, *, issuer, audience, clock):
        self.issuer = issuer
        self.audience = audience
        self.clock = clock
        self.keys = {}
        self.active_kid = None

    def add_initial_key(self, kid, secret):
        if self.active_kid is not None or kid in self.keys:
            raise ValueError("initial key already configured")
        self.keys[kid] = FakeKey(secret.encode(), "active")
        self.active_kid = kid

    def rotate(self, kid, secret):
        if not kid or kid in self.keys:
            raise ValueError("key ID must be new and non-empty")
        if self.active_kid is None:
            raise ValueError("no active signing key")
        self.keys[self.active_kid].state = "verify_only"
        self.keys[kid] = FakeKey(secret.encode(), "active")
        self.active_kid = kid

    def revoke(self, kid):
        key = self.keys.get(kid)
        if key is None:
            raise KeyError(kid)
        key.state = "revoked"
        if self.active_kid == kid:
            self.active_kid = None

    def retire(self, kid):
        key = self.keys.get(kid)
        if key is None:
            raise KeyError(kid)
        if key.state == "active":
            raise ValueError("active key cannot be retired")
        del self.keys[kid]

    def issue(self, *, subject, lifetime=300, jti=None):
        if self.active_kid is None:
            raise CredentialRejected("no active signing key")
        now = self.clock()
        claims = {
            "iss": self.issuer,
            "sub": subject,
            "aud": self.audience,
            "iat": now,
            "exp": now + lifetime,
            "jti": jti or uuid4().hex,
        }
        header = {"alg": "FAKE-HMAC-SHA256-TEST-ONLY", "kid": self.active_kid}
        encoded_header = _b64(json.dumps(header, sort_keys=True, separators=(",", ":")).encode())
        encoded_claims = _b64(json.dumps(claims, sort_keys=True, separators=(",", ":")).encode())
        signing_input = f"{encoded_header}.{encoded_claims}".encode()
        signature = hmac.new(self.keys[self.active_kid].secret, signing_input, hashlib.sha256).digest()
        return f"{encoded_header}.{encoded_claims}.{_b64(signature)}"

    def verify(self, token, *, expected_issuer=None, expected_audience=None, max_lifetime=900):
        try:
            encoded_header, encoded_claims, encoded_signature = token.split(".")
            header = json.loads(_unb64(encoded_header))
            claims = json.loads(_unb64(encoded_claims))
            kid = header["kid"]
            key = self.keys.get(kid)
        except Exception as exc:
            raise CredentialRejected("malformed credential") from exc

        if header.get("alg") != "FAKE-HMAC-SHA256-TEST-ONLY" or key is None:
            raise CredentialRejected("unknown key or algorithm")
        if key.state == "revoked":
            raise CredentialRejected("signing key revoked")
        signing_input = f"{encoded_header}.{encoded_claims}".encode()
        expected = hmac.new(key.secret, signing_input, hashlib.sha256).digest()
        try:
            supplied = _unb64(encoded_signature)
        except Exception as exc:
            raise CredentialRejected("malformed signature") from exc
        if not hmac.compare_digest(expected, supplied):
            raise CredentialRejected("signature mismatch")

        now = self.clock()
        issuer = self.issuer if expected_issuer is None else expected_issuer
        audience = self.audience if expected_audience is None else expected_audience
        if claims.get("iss") != issuer or claims.get("aud") != audience:
            raise CredentialRejected("issuer or audience mismatch")
        if not isinstance(claims.get("sub"), str) or not claims["sub"].strip():
            raise CredentialRejected("subject missing")
        if not isinstance(claims.get("jti"), str) or not claims["jti"].strip():
            raise CredentialRejected("unique credential ID missing")
        if (isinstance(claims.get("iat"), bool) or not isinstance(claims.get("iat"), int)
                or isinstance(claims.get("exp"), bool) or not isinstance(claims.get("exp"), int)
                or claims["iat"] > now or claims["exp"] <= now
                or claims["exp"] <= claims["iat"]
                or claims["exp"] - claims["iat"] > max_lifetime):
            raise CredentialRejected("invalid credential time bounds")
        return claims


class WorkloadCredentialKeyLifecycleContractTests(unittest.TestCase):
    def setUp(self):
        self.now = 10_000
        self.ring = FakeKeyRing(
            issuer="https://identity.example.internal",
            audience="ai-group-workload",
            clock=lambda: self.now,
        )
        self.ring.add_initial_key("key-2026-01", "fake-secret-one")

    def test_rotation_uses_new_key_and_keeps_old_key_verify_only_during_overlap(self):
        old_token = self.ring.issue(subject="tia.agent.research")
        self.ring.rotate("key-2026-02", "fake-secret-two")
        new_token = self.ring.issue(subject="tia.agent.research")

        self.assertEqual("key-2026-02", json.loads(_unb64(new_token.split(".")[0]))["kid"])
        self.assertEqual("tia.agent.research", self.ring.verify(old_token)["sub"])
        self.assertEqual("tia.agent.research", self.ring.verify(new_token)["sub"])
        self.assertEqual("verify_only", self.ring.keys["key-2026-01"].state)
        self.assertEqual("active", self.ring.keys["key-2026-02"].state)

    def test_revocation_immediately_rejects_credentials_signed_by_revoked_key(self):
        token = self.ring.issue(subject="tia.agent.discovery")
        self.ring.revoke("key-2026-01")
        with self.assertRaises(CredentialRejected):
            self.ring.verify(token)

    def test_retired_key_is_not_accepted_after_overlap_window(self):
        token = self.ring.issue(subject="tia.agent.discovery")
        self.ring.rotate("key-2026-02", "fake-secret-two")
        self.ring.retire("key-2026-01")
        with self.assertRaises(CredentialRejected):
            self.ring.verify(token)

    def test_unknown_key_id_is_rejected(self):
        token = self.ring.issue(subject="tia.agent.discovery")
        header, claims, signature = token.split(".")
        changed = json.loads(_unb64(header))
        changed["kid"] = "unregistered-key"
        encoded = _b64(json.dumps(changed, sort_keys=True, separators=(",", ":")).encode())
        with self.assertRaises(CredentialRejected):
            self.ring.verify(f"{encoded}.{claims}.{signature}")

    def test_signature_tampering_is_rejected(self):
        token = self.ring.issue(subject="tia.agent.discovery")
        header, claims, signature = token.split(".")
        tampered = ("A" if signature[0] != "A" else "B") + signature[1:]
        with self.assertRaises(CredentialRejected):
            self.ring.verify(f"{header}.{claims}.{tampered}")

    def test_issuer_and_audience_are_exactly_bound(self):
        token = self.ring.issue(subject="tia.agent.discovery")
        with self.assertRaises(CredentialRejected):
            self.ring.verify(token, expected_issuer="https://wrong.example")
        with self.assertRaises(CredentialRejected):
            self.ring.verify(token, expected_audience="other-system")

    def test_expired_future_and_overlong_credentials_are_rejected(self):
        expired = self.ring.issue(subject="tia.agent.discovery", lifetime=1)
        self.now += 1
        with self.assertRaises(CredentialRejected):
            self.ring.verify(expired)

        self.now = 20_000
        future = self.ring.issue(subject="tia.agent.discovery")
        claims = json.loads(_unb64(future.split(".")[1]))
        claims["iat"] = self.now + 1
        claims["exp"] = self.now + 100
        with self.assertRaises(CredentialRejected):
            self._verify_modified_claims(future, claims)

        overlong = self.ring.issue(subject="tia.agent.discovery", lifetime=901)
        with self.assertRaises(CredentialRejected):
            self.ring.verify(overlong, max_lifetime=900)

    def _verify_modified_claims(self, token, claims):
        header = token.split(".")[0]
        encoded_claims = _b64(json.dumps(claims, sort_keys=True, separators=(",", ":")).encode())
        # Keep the original signature deliberately: altered claims must fail integrity.
        return self.ring.verify(f"{header}.{encoded_claims}.{token.split('.')[2]}")

    def test_each_issued_credential_has_a_distinct_jti(self):
        first = self.ring.issue(subject="tia.agent.discovery")
        second = self.ring.issue(subject="tia.agent.discovery")
        self.assertNotEqual(self.ring.verify(first)["jti"], self.ring.verify(second)["jti"])

    def test_revoked_signing_key_cannot_be_used_for_new_credentials(self):
        self.ring.revoke("key-2026-01")
        with self.assertRaises(CredentialRejected):
            self.ring.issue(subject="tia.agent.discovery")


if __name__ == "__main__":
    unittest.main()
