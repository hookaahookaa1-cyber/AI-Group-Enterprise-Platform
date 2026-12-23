from datetime import datetime, timedelta, timezone
from types import MappingProxyType, SimpleNamespace
import unittest

from group_foundation.models import Scope
from tia.agents.model_routing import DataClassification
from tia.agents.task_payload_classification import (
    AttestedTaskClassificationResolver, TaskPayloadClassificationAttestation,
    TaskPayloadClassificationError, TaskPayloadSourceBinding,
    canonical_payload_digest, payload_leaf_paths,
)


class Attestor:
    def __init__(self, receipt): self.receipt = receipt
    def attest_task_payload(self, task): return self.receipt


class TaskPayloadClassificationTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 23, 10, tzinfo=timezone.utc)
        self.task = SimpleNamespace(
            task_id="task-1", request_id="request-1", role_id="tia.agent.discovery",
            input_contract="DiscoveryProfile",
            scope=Scope(group_id="g1", company_id="c1", business_id="b1"),
            input_payload={"query": "industrial pumps", "sources": ["s1", "s2"]},
        )

    def receipt(self, bindings=None, classification=DataClassification.PUBLIC, payload=None, expiry=None):
        bindings = bindings or (TaskPayloadSourceBinding(
            "source-1", 3, payload_leaf_paths(self.task.input_payload), ("evidence-1",),
            "policy-1", "model_processing", classification, True),)
        return TaskPayloadClassificationAttestation(
            "attestation-1", "trusted-intake-v1", self.task.task_id, self.task.request_id,
            self.task.role_id, self.task.input_contract, self.task.scope,
            canonical_payload_digest(self.task.input_payload if payload is None else payload),
            classification, bindings, self.now-timedelta(minutes=1),
            expiry or self.now+timedelta(minutes=5))

    def resolver(self, receipt):
        return AttestedTaskClassificationResolver(Attestor(receipt), clock=lambda: self.now)

    def test_canonical_digest_and_leaf_paths_support_immutable_task_payloads(self):
        immutable = MappingProxyType({
            "query": "industrial pumps",
            "filters": (MappingProxyType({"country": "EG"}),),
        })
        mutable_equivalent = {
            "query": "industrial pumps",
            "filters": [{"country": "EG"}],
        }
        self.assertEqual(
            canonical_payload_digest(immutable),
            canonical_payload_digest(mutable_equivalent),
        )
        self.assertEqual(
            payload_leaf_paths(immutable),
            ("/filters/0/country", "/query"),
        )

    def test_non_string_immutable_mapping_keys_are_rejected(self):
        with self.assertRaises(TaskPayloadClassificationError):
            canonical_payload_digest(MappingProxyType({1: "not-json"}))
        with self.assertRaises(TaskPayloadClassificationError):
            payload_leaf_paths(MappingProxyType({1: "not-json"}))

    def test_exact_complete_public_attestation(self):
        self.assertEqual(self.resolver(self.receipt()).resolve(self.task), DataClassification.PUBLIC)

    def test_payload_and_business_mutations_rejected(self):
        receipt = self.receipt()
        self.task.input_payload["query"] = "changed"
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(receipt).resolve(self.task)
        self.task.input_payload["query"] = "industrial pumps"
        self.task.scope = Scope(group_id="g1", company_id="c1", business_id="b2")
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(receipt).resolve(self.task)

    def test_incomplete_and_overlapping_coverage_rejected(self):
        b1 = TaskPayloadSourceBinding("s1", 1, ("/query",), ("e1",), "p1",
                                      "model_processing", DataClassification.PUBLIC, True)
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(self.receipt((b1,))).resolve(self.task)
        b2 = TaskPayloadSourceBinding("s2", 1, ("/query",), ("e2",), "p2",
                                      "model_processing", DataClassification.PUBLIC, True)
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(self.receipt((b1,b2))).resolve(self.task)

    def test_mixed_sources_resolve_most_restrictive(self):
        paths = payload_leaf_paths(self.task.input_payload)
        bindings = (
            TaskPayloadSourceBinding("public", 1, (paths[0],), ("e1",), "p1",
                                     "model_processing", DataClassification.PUBLIC, True),
            TaskPayloadSourceBinding("private", 2, paths[1:], ("e2",), "p2",
                                     "model_processing", DataClassification.BUSINESS_CONFIDENTIAL, True),
        )
        receipt = self.receipt(bindings, DataClassification.BUSINESS_CONFIDENTIAL)
        self.assertEqual(self.resolver(receipt).resolve(self.task), DataClassification.BUSINESS_CONFIDENTIAL)

    def test_transfer_denial_and_expiry_fail_closed(self):
        denied = TaskPayloadSourceBinding("s1", 1, payload_leaf_paths(self.task.input_payload),
                                          ("e1",), "p1", "model_processing",
                                          DataClassification.PUBLIC, False)
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(self.receipt((denied,))).resolve(self.task)
        with self.assertRaises(TaskPayloadClassificationError):
            self.resolver(self.receipt(expiry=self.now-timedelta(seconds=1))).resolve(self.task)

    def test_attestation_is_task_identity_bound(self):
        receipt = self.receipt()
        self.task.task_id = "other-task"
        with self.assertRaises(TaskPayloadClassificationError): self.resolver(receipt).resolve(self.task)


if __name__ == "__main__":
    unittest.main()
