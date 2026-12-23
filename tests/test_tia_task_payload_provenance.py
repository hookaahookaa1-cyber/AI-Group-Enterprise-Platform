from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest

from group_foundation.models import Scope
from tia.agents.model_routing import DataClassification
from tia.agents.task_payload_classification import canonical_payload_digest
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    TaskPayloadEvidenceBinding,
    TaskPayloadFieldBinding,
    TaskPayloadProvenanceError,
    TaskPayloadProvenanceManifest,
    ManifestTaskClassificationResolver,
    validate_task_payload_provenance,
)


class _ManifestAttestor:
    def __init__(self, manifest):
        self.manifest = manifest

    def attest_task_payload(self, task):
        return self.manifest


class TaskPayloadProvenanceManifestTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
        self.task = SimpleNamespace(
            task_id="task-1",
            request_id="request-1",
            role_id="tia.agent.discovery",
            input_contract="DiscoveryProfile",
            scope=Scope(group_id="g1", company_id="c1", business_id="b1"),
            input_payload={"query": "industrial pumps", "country": "EG"},
        )
        self.receipt = D03EvidenceIntegrityReceipt(
            evidence_id="research-evidence-1",
            evidence_version=2,
            project_id="project-1",
            source_id="source-1",
            source_version=4,
            document_ref="object://d03/research-evidence-1",
            content_hash="sha256:" + "a" * 64,
            size_bytes=128,
            scope=self.task.scope,
            storage_verifier_id="d03-document-storage-verifier",
            verification_ref="d03-integrity-verification-1",
            verified_at=self.now - timedelta(seconds=30),
        )
        self.evidence = TaskPayloadEvidenceBinding(
            research_evidence_id="research-evidence-1",
            document_ref=self.receipt.document_ref,
            content_hash=self.receipt.content_hash,
            project_id="project-1",
            source_id="source-1",
            source_version=4,
            evidence_version=2,
            integrity_receipt=self.receipt,
        )

    def binding(self, path):
        return TaskPayloadFieldBinding(
            payload_path=path,
            source_id="source-1",
            source_version=4,
            project_id="project-1",
            evidence=(self.evidence,),
            policy_verification_ref="policy-verification-1",
            permitted_use="model_processing",
            destination_class="unpaid_external_model",
            transfer_authorization_ref="transfer-authorization-1",
            transfer_allowed=True,
            classification=DataClassification.PUBLIC,
        )

    def manifest(self, bindings=None, *, payload=None, expires=None):
        return TaskPayloadProvenanceManifest(
            manifest_ref="intake-manifest-1",
            attestor_id="trusted-intake-v1",
            task_id=self.task.task_id,
            request_id=self.task.request_id,
            role_id=self.task.role_id,
            input_contract=self.task.input_contract,
            scope=self.task.scope,
            payload_sha256=canonical_payload_digest(
                self.task.input_payload if payload is None else payload,
            ),
            issued_at=self.now - timedelta(minutes=1),
            expires_at=expires or self.now + timedelta(minutes=5),
            field_bindings=tuple(bindings or (
                self.binding("/query"), self.binding("/country"),
            )),
        )

    def test_exact_complete_manifest_returns_source_classification(self):
        self.assertEqual(
            validate_task_payload_provenance(
                self.task, self.manifest(), now=self.now,
            ),
            DataClassification.PUBLIC,
        )

    def test_payload_scope_and_task_identity_mutations_fail_closed(self):
        manifest = self.manifest()
        self.task.input_payload["query"] = "mutated"
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(self.task, manifest, now=self.now)
        self.task.input_payload["query"] = "industrial pumps"
        self.task.scope = Scope(group_id="g1", company_id="c1", business_id="b2")
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(self.task, manifest, now=self.now)

    def test_missing_duplicate_or_unknown_field_path_rejected(self):
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task, self.manifest((self.binding("/query"),)), now=self.now,
            )
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task, self.manifest((self.binding("/query"), self.binding("/query"))),
                now=self.now,
            )
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task, self.manifest((self.binding("/query"), self.binding("/unknown"))),
                now=self.now,
            )

    def test_source_version_project_and_evidence_identity_must_match(self):
        wrong_version = replace(self.evidence, source_version=3)
        with self.assertRaises(ValueError):
            replace(self.binding("/query"), evidence=(wrong_version,))
        wrong_project = replace(self.evidence, project_id="other-project")
        with self.assertRaises(ValueError):
            replace(self.binding("/query"), evidence=(wrong_project,))
        wrong_source = replace(self.evidence, source_id="other-source")
        with self.assertRaises(ValueError):
            replace(self.binding("/query"), evidence=(wrong_source,))
        with self.assertRaises(ValueError):
            replace(self.evidence, document_ref="object://d03/other")

    def test_integrity_receipt_must_match_exact_d03_scope(self):
        wrong_scope_receipt = replace(
            self.receipt,
            scope=Scope(group_id="g1", company_id="c1", business_id="b2"),
        )
        wrong_scope_evidence = replace(
            self.evidence, integrity_receipt=wrong_scope_receipt,
        )
        manifest = self.manifest((
            replace(self.binding("/query"), evidence=(wrong_scope_evidence,)),
            self.binding("/country"),
        ))
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(self.task, manifest, now=self.now)

    def test_policy_destination_denial_and_expiry_rejected(self):
        denied = replace(self.binding("/query"), transfer_allowed=False)
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task, self.manifest((denied, self.binding("/country"))),
                now=self.now,
            )
        wrong_destination = replace(self.binding("/query"), destination_class="internal_only")
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task, self.manifest((wrong_destination, self.binding("/country"))),
                now=self.now,
            )
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(
                self.task,
                self.manifest(expires=self.now - timedelta(seconds=1)),
                now=self.now,
            )

    def test_stale_d03_readback_receipt_is_rejected(self):
        stale_receipt = replace(
            self.receipt, verified_at=self.now - timedelta(minutes=2),
        )
        stale_evidence = replace(
            self.evidence, integrity_receipt=stale_receipt,
        )
        manifest = self.manifest((
            replace(self.binding("/query"), evidence=(stale_evidence,)),
            self.binding("/country"),
        ))
        with self.assertRaises(TaskPayloadProvenanceError):
            validate_task_payload_provenance(self.task, manifest, now=self.now)

    def test_manifest_resolver_implements_existing_runtime_port(self):
        resolver = ManifestTaskClassificationResolver(
            _ManifestAttestor(self.manifest()), clock=lambda: self.now,
        )
        self.assertEqual(resolver.resolve(self.task), DataClassification.PUBLIC)

    def test_manifest_resolver_fails_closed_when_attestor_fails(self):
        class BrokenAttestor:
            def attest_task_payload(self, task):
                raise RuntimeError("unavailable")

        resolver = ManifestTaskClassificationResolver(
            BrokenAttestor(), clock=lambda: self.now,
        )
        with self.assertRaises(TaskPayloadProvenanceError):
            resolver.resolve(self.task)

    def test_mixed_classification_is_most_restrictive(self):
        confidential = replace(
            self.binding("/country"),
            classification=DataClassification.BUSINESS_CONFIDENTIAL,
        )
        self.assertEqual(
            validate_task_payload_provenance(
                self.task, self.manifest((self.binding("/query"), confidential)),
                now=self.now,
            ),
            DataClassification.BUSINESS_CONFIDENTIAL,
        )


if __name__ == "__main__":
    unittest.main()
