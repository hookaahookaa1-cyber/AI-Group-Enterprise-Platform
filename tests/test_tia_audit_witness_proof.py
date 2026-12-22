from __future__ import annotations

import json
import unittest

from tia.agents.audit_witness_proof import (
    TIAProofCanonicalizationError,
    TIAProofDomain,
    TIAProofVerificationError,
    canonicalize_json,
    canonicalize_record,
    domain_separated_message,
    ed25519_key_id,
    sha256_digest,
    sign_record,
    verify_record,
)


class TIAAuditWitnessProofPrimitiveTests(unittest.TestCase):
    def test_rfc8785_number_serialization_vector(self):
        record = {"numbers": [333333333.33333329, 1e30, 4.50, 2e-3, 1e-27]}
        self.assertEqual(
            canonicalize_record(record),
            b'{"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27]}',
        )

    def test_rfc8785_utf16_property_sorting_vector(self):
        record = {
            chr(0x20AC): "Euro Sign", chr(0x000D): "Carriage Return",
            chr(0xFB33): "Hebrew Letter Dalet With Dagesh", "1": "One",
            chr(0x1F600): "Emoji", chr(0x0080): "Control",
            chr(0x00F6): "Latin Small Letter O With Diaeresis",
        }
        self.assertEqual(
            list(json.loads(canonicalize_record(record)).keys()),
            [chr(0x000D), "1", chr(0x0080), chr(0x00F6), chr(0x20AC), chr(0x1F600), chr(0xFB33)],
        )

    def test_property_order_is_deterministic(self):
        self.assertEqual(
            canonicalize_record({"z": 1, "a": {"y": 2, "b": 3}}),
            b'{"a":{"b":3,"y":2},"z":1}',
        )

    def test_strict_json_rejects_duplicate_members_and_non_finite_numbers(self):
        with self.assertRaises(TIAProofCanonicalizationError):
            canonicalize_json(b'{"scope":"B-1","scope":"B-2"}')
        with self.assertRaises(TIAProofCanonicalizationError):
            canonicalize_json(b'{"value":NaN}')

    def test_rejects_unsafe_integer_nonfinite_float_and_unpaired_surrogate(self):
        for record in ({"n": 1 << 60}, {"n": float("inf")}, {"s": "\\ud800"}):
            with self.subTest(record=record):
                with self.assertRaises(TIAProofCanonicalizationError):
                    canonicalize_record(record)

    def test_rejects_non_string_keys_and_python_only_values(self):
        with self.assertRaises(TIAProofCanonicalizationError):
            canonicalize_record({1: "bad"})
        with self.assertRaises(TIAProofCanonicalizationError):
            canonicalize_record({"tuple": (1, 2)})

    def test_tia_domains_are_distinct_and_separate_from_group_tool_domains(self):
        record = {"manifest_id": "M-1", "count": 2}
        manifest = domain_separated_message(record, TIAProofDomain.MANIFEST)
        receipt = domain_separated_message(record, TIAProofDomain.RECEIPT)
        self.assertNotEqual(manifest, receipt)
        self.assertTrue(manifest.startswith(b"TIA-EC08/AUDIT-WITNESS/MANIFEST/v1\\x00"))
        self.assertNotEqual(
            sha256_digest(record, TIAProofDomain.MANIFEST),
            sha256_digest(record, TIAProofDomain.RECEIPT),
        )

    def test_ed25519_matches_rfc8032_test_vector_one(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc4"
            "4449c5697b326919703bac031cae7f60"
        )
        private_key = Ed25519PrivateKey.from_private_bytes(seed)
        self.assertEqual(
            private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex(),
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

        private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        record = {"source_event_id": "EV-1", "state": "COMMITTED"}
        signature = sign_record(private_key, record, TIAProofDomain.RECEIPT)
        verify_record(private_key.public_key(), record, signature, TIAProofDomain.RECEIPT)
        with self.assertRaises(TIAProofVerificationError):
            verify_record(
                private_key.public_key(), {**record, "state": "PREPARED"},
                signature, TIAProofDomain.RECEIPT,
            )
        with self.assertRaises(TIAProofVerificationError):
            verify_record(
                private_key.public_key(), record, signature[:-1] + bytes([signature[-1] ^ 1]),
                TIAProofDomain.RECEIPT,
            )

    def test_cross_domain_signature_is_rejected(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        private_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
        record = {"source_event_id": "EV-2"}
        signature = sign_record(private_key, record, TIAProofDomain.MANIFEST)
        with self.assertRaises(TIAProofVerificationError):
            verify_record(private_key.public_key(), record, signature, TIAProofDomain.RECEIPT)

    def test_key_id_is_stable_and_domain_separated(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

        public_key = Ed25519PrivateKey.from_private_bytes(bytes(range(32))).public_key()
        self.assertEqual(ed25519_key_id(public_key), ed25519_key_id(public_key))
        self.assertTrue(ed25519_key_id(public_key).startswith("ed25519-sha256:"))


if __name__ == "__main__":
    unittest.main()
