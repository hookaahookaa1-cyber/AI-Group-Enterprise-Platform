import json
import unittest

from group_operating_systems.tools.audit_witness_proof import (
    ProofCanonicalizationError,
    ProofDomain,
    ProofVerificationError,
    canonicalize_json,
    canonicalize_record,
    domain_separated_message,
    sha256_digest,
    sign_record,
    verify_record,
)


class AuditWitnessProofPrimitiveTests(unittest.TestCase):
    def test_rfc8785_number_serialization_vector(self):
        record = {
            "numbers": [
                333333333.33333329,
                1e30,
                4.50,
                2e-3,
                1e-27,
            ],
        }
        self.assertEqual(
            canonicalize_record(record),
            b'{"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27]}',
        )


    def test_rfc8785_utf16_property_sorting_vector(self):
        record = {
            chr(0x20AC): "Euro Sign",
            chr(0x000D): "Carriage Return",
            chr(0xFB33): "Hebrew Letter Dalet With Dagesh",
            "1": "One",
            chr(0x1F600): "Emoji: Grinning Face",
            chr(0x0080): "Control",
            chr(0x00F6): "Latin Small Letter O With Diaeresis",
        }
        canonical = canonicalize_record(record)
        self.assertEqual(
            list(json.loads(canonical).keys()),
            [
                chr(0x000D), "1", chr(0x0080), chr(0x00F6),
                chr(0x20AC), chr(0x1F600), chr(0xFB33),
            ],
        )

    def test_property_order_is_deterministic(self):
        first = {"z": 1, "a": {"y": 2, "b": 3}}
        second = {"a": {"b": 3, "y": 2}, "z": 1}
        expected = b'{"a":{"b":3,"y":2},"z":1}'
        self.assertEqual(canonicalize_record(first), expected)
        self.assertEqual(canonicalize_record(second), expected)

    def test_canonicalization_preserves_unicode_without_normalization(self):
        composed = canonicalize_record({"value": "\u00e9"})
        decomposed = canonicalize_record({"value": "e\u0301"})
        self.assertNotEqual(composed, decomposed)

    def test_strict_json_parser_rejects_duplicate_members(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_json(b'{"scope":"G-1","scope":"G-2"}')

    def test_strict_json_parser_rejects_non_finite_constants(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_json(b'{"value":NaN}')

    def test_large_integer_is_rejected_before_signing(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_record({"sequence": 1 << 60})

    def test_non_finite_float_is_rejected(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_record({"value": float("inf")})

    def test_unpaired_surrogate_is_rejected(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_record({"value": "\ud800"})

    def test_non_string_object_key_is_rejected(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_record({1: "not a JSON object key"})

    def test_python_tuple_is_not_silently_converted_to_json_array(self):
        with self.assertRaises(ProofCanonicalizationError):
            canonicalize_record({"value": (1, 2)})

    def test_domains_produce_distinct_hash_and_signature_preimages(self):
        record = {"manifest_id": "M-1", "count": 2}
        manifest_message = domain_separated_message(record, ProofDomain.MANIFEST)
        receipt_message = domain_separated_message(record, ProofDomain.RECEIPT)
        self.assertNotEqual(manifest_message, receipt_message)
        self.assertNotEqual(
            sha256_digest(record, ProofDomain.MANIFEST),
            sha256_digest(record, ProofDomain.RECEIPT),
        )


    def test_ed25519_matches_rfc8032_test_vector_one(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc4"
            "4449c5697b326919703bac031cae7f60"
        )
        private_key = Ed25519PrivateKey.from_private_bytes(seed)
        public_key = private_key.public_key()
        self.assertEqual(
            public_key.public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
            "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        )
        self.assertEqual(
            private_key.sign(b"").hex(),
            "e5564300c360ac729086e2cc806e828a"
            "84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46b"
            "d25bf5f0595bbe24655141438e7a100b",
        )

    def test_ed25519_sign_verify_and_tamper_rejection(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc4"
            "4449c5697b326919703bac031cae7f60"
        )
        private_key = Ed25519PrivateKey.from_private_bytes(seed)
        public_key = private_key.public_key()
        record = {"event_id": "EV-1", "state": "COMMITTED"}
        signature = sign_record(private_key, record, ProofDomain.RECEIPT)

        verify_record(public_key, record, signature, ProofDomain.RECEIPT)
        with self.assertRaises(ProofVerificationError):
            verify_record(
                public_key,
                {"event_id": "EV-1", "state": "PREPARED"},
                signature,
                ProofDomain.RECEIPT,
            )
        with self.assertRaises(ProofVerificationError):
            verify_record(public_key, record, signature[:-1] + bytes([signature[-1] ^ 1]), ProofDomain.RECEIPT)

    def test_cross_domain_signature_is_rejected(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        record = {"event_id": "EV-2"}
        signature = sign_record(private_key, record, ProofDomain.MANIFEST)
        with self.assertRaises(ProofVerificationError):
            verify_record(private_key.public_key(), record, signature, ProofDomain.RECEIPT)


def load_tests(loader, standard_tests, pattern):
    """Keep trust-policy tests in the established focused workflow entry point."""
    standard_tests.addTests(loader.loadTestsFromName("tests.test_group_tool_audit_witness_trust"))
    return standard_tests


if __name__ == "__main__":
    unittest.main()
