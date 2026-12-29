"""Prepared final-batch acceptance tests for D03 research and intelligence."""
import sqlite3
import os
from dataclasses import replace
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None
import hashlib
import unittest
from decimal import Decimal
from group_foundation.models import Scope, Business, Company, Employee, EvidenceRecord, EvidenceStatus, Group
from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore
from group_foundation.filesystem_evidence_store import FileSystemEvidenceContentStore
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.trusted_identity import TrustedPrincipal,TrustedRequestContext
from group_operating_systems.research.models import (
    ResearchSource,ResearchProject,ResearchEvidence,ResearchFinding,ResearchReport,
    ResearchStatus,ResearchSourceType,ResearchTrustTier,ResearchEvidenceStatus,ResearchFindingStatus,
)
from group_operating_systems.research.repository import SQLiteResearchRepository, ResearchRecordConflict
from group_operating_systems.research.transfer_attestation import ModelProcessingTransferAttestationVerifier
from group_operating_systems.research.foundation_evidence_storage import FoundationBusinessEvidenceObjectReader
from group_operating_systems.research.postgres_repository import (
    PostgreSQLResearchRepository, apply_research_postgres_migrations,
    verify_research_postgres_migrations,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourcePolicyVerificationReceipt,
)
from group_operating_systems.research.model_processing_policy import (
    MODEL_PROCESSING_PURPOSE, ModelProcessingSourceAuthorization,
    ProviderTransferDisposition, UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from group_operating_systems.research.service import ResearchIntelligenceApplicationService,ResearchServiceError


def _actor(employee,principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _SourcePolicy:
    def verify_source_policy(
        self, locator, *, source_id, source_version, scope, permitted_use,
        retrieval_mode, purpose, terms_ref, license_ref, access_policy_ref,
        robots_policy_ref, now,
    ):
        valid = (
            locator.startswith("https://")
            and terms_ref.startswith("terms://")
            and license_ref.startswith("license://")
            and access_policy_ref.startswith("access://")
            and robots_policy_ref.startswith("robots://")
            and retrieval_mode == "manual"
        )
        status = PolicyVerification.VERIFIED if valid else PolicyVerification.UNKNOWN
        return SourcePolicyVerificationReceipt(
            verification_ref="policy-verification:" + source_id,
            verifier_id="synthetic-d03-policy-verifier",
            source_id=source_id, source_version=source_version, scope=scope,
            source_locator=locator, permitted_use=permitted_use,
            retrieval_mode=retrieval_mode, purpose=purpose,
            terms_ref=terms_ref, license_ref=license_ref,
            access_policy_ref=access_policy_ref, robots_policy_ref=robots_policy_ref,
            terms_verification=status, license_verification=status,
            access_verification=status, robots_verification=status,
            terms_evidence_ref="evidence://terms" if valid else None,
            license_evidence_ref="evidence://license" if valid else None,
            access_evidence_ref="evidence://access" if valid else None,
            robots_evidence_ref="evidence://robots" if valid else None,
            verified_at=now, expires_at="2027-01-20T10:00:00Z",
        )



class _ModelProcessingAuthorizer:
    def authorize_model_processing_source(
        self, context, *, source_id, source_version, scope, project_id,
        project_version, evidence_ids, evidence_versions, evidence_content_hashes,
        destination_class, correlation_id,
    ):
        self.project_id = project_id
        self.project_version = project_version
        self.evidence_ids = evidence_ids
        self.evidence_versions = evidence_versions
        self.evidence_content_hashes = evidence_content_hashes
        return ModelProcessingSourceAuthorization(
            authorization_ref="transfer:" + source_id,
            authorizer_id="synthetic-transfer-authorizer",
            source_id=source_id, source_version=source_version, scope=scope,
            project_id=project_id,
            project_version=project_version,
            evidence_ids=evidence_ids,
            evidence_versions=evidence_versions,
            evidence_content_hashes=evidence_content_hashes,
            purpose=MODEL_PROCESSING_PURPOSE,
            destination_class=destination_class,
            disposition=ProviderTransferDisposition.ALLOW,
            policy_verification_ref="policy-verification:" + source_id,
            verified_evidence_refs=(
                "evidence://terms", "evidence://license",
                "evidence://access", "evidence://robots",
            ),
            issued_at="2026-11-28T14:55:00Z",
            expires_at="2026-11-28T15:10:00Z",
        )


class _Capture:
    def verify_capture(self,url,*,source,project,published_at,retrieved_at,content_hash,extraction_method):
        return url.startswith(source.source_locator) and len(content_hash)>=32 and extraction_method=="manual_reference_capture"


class _DocumentStorage:
    verifier_id = "synthetic-d03-document-storage-reader"

    def __init__(self):
        self.payload = b"synthetic canonical D03 evidence object bytes"
        self.read_calls = []

    def verify_evidence_object(self,ref,*,content_hash,scope):
        return ref.startswith("object://verified/") and len(content_hash)>=32

    def read_evidence_object(self,ref,*,scope):
        if not ref.startswith("object://verified/") or not isinstance(scope,Scope):
            raise ValueError("exact D03 object and scope required")
        self.read_calls.append((ref, scope))
        return self.payload


class _Qualified:
    def is_qualified_reviewer(self,employee,*,review_type,scope): return employee=="EMP-REVIEWER"


class _FindingVerifier:
    def validate_claim(self,claim,*,evidence,confidence,confidence_rationale,limitations,scope):
        return bool(claim) and bool(evidence) and all(x.status==ResearchEvidenceStatus.VERIFIED for x in evidence) and bool(limitations)


class _ReportVerifier:
    def verify_report_integrity(self,report,*,repository):
        return bool(report.finding_refs) and bool(report.assumptions) and bool(report.limitations) and all(
            repository.get("finding",ref).status==ResearchFindingStatus.REVIEWED for ref in report.finding_refs)


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope): return ref=="APR-OWNER-"+task_id


class _Audit:
    def __init__(self): self.events=[]
    def record_research_event(self,**event): self.events.append(event)
    def record_research_read(self,**event): self.events.append(event)


class ResearchIntelligenceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GROUP-001",company_id="CO-001",business_id="BUS-001")
        self.repo=SQLiteResearchRepository(self.db)
        self.audit=_Audit()
        self.service=ResearchIntelligenceApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),source_policy_verifier=_SourcePolicy(),
            evidence_capture_verifier=_Capture(),document_storage_verifier=_DocumentStorage(),
            qualified_reviewer=None,finding_verifier=_FindingVerifier(),
            report_verifier=_ReportVerifier(),approval_verifier=_Approval(),
            repository=self.repo,audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={key:"p."+key for key in (
                "source.create","source.review","source.approve","project.create","project.activate",
                "evidence.capture","evidence.verify","finding.create","finding.review",
                "report.create","report.review","report.approve","research.read")},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def prepare_report(self, *, evidence_document_ref="object://verified/evidence/001"):
        source=ResearchSource("SRC-001",self.scope,"Official trade registry",
            ResearchSourceType.OFFICIAL_REGISTRY,ResearchTrustTier.TIER_1,
            "https://registry.example.invalid","Public company registry research",
            "terms://registry-v1","license://public-records-v1","access://public-read",
            "robots://allow-manual","manual",30,"EMP-RESEARCHER","2026-11-28T09:00:00Z")
        self.service.create_source_draft(_actor("EMP-RESEARCHER","p-research"),source,correlation_id="r1")
        self.service.review_source(_actor("EMP-RESEARCHER","p-research"),"SRC-001",correlation_id="r2")
        self.service.approve_source(_actor("EMP-OWNER","p-owner"),"SRC-001",
            approval_ref="APR-OWNER-SRC-001",correlation_id="r3")
        project=ResearchProject("PROJ-001",self.scope,"Regional industrial market research",
            "What is the sourced market structure?","Support a go/no-go decision",
            "Industrial inputs","North Africa","2026-01-01","2026-11-28",
            "Primary-source desk research",("SRC-001",),"EMP-RESEARCHER","2026-11-28T09:30:00Z")
        self.service.create_project(_actor("EMP-RESEARCHER","p-research"),project,correlation_id="r4")
        self.service.activate_project(_actor("EMP-OWNER","p-owner"),"PROJ-001",
            approval_ref="APR-OWNER-PROJ-001",correlation_id="r5")
        evidence=ResearchEvidence("EVD-001","PROJ-001","SRC-001",self.scope,
            "https://registry.example.invalid/entity/001","Official registry",
            "Published company record","2026-10-01","2026-11-28T10:00:00Z",
            evidence_document_ref,hashlib.sha256(self.service.document_storage_verifier.payload).hexdigest(),"registry-2026-10",
            "manual_reference_capture","EMP-RESEARCHER")
        self.service.capture_evidence(_actor("EMP-RESEARCHER","p-research"),evidence,correlation_id="r6")
        self.service.verify_evidence(_actor("EMP-RESEARCHER","p-research"),"EVD-001",correlation_id="r7")
        finding=ResearchFinding("FND-001","PROJ-001",self.scope,
            "The registry lists an active legal entity at the captured date",
            "registry_fact",("EVD-001",),Decimal("0.9"),
            "One Tier-1 official registry source directly supports the claim",
            "Status reflects the source capture date only","EMP-RESEARCHER","2026-11-28T11:00:00Z")
        self.service.create_finding(_actor("EMP-RESEARCHER","p-research"),finding,correlation_id="r8")
        self.service.review_finding(_actor("EMP-RESEARCHER","p-research"),"FND-001",correlation_id="r9")
        report=ResearchReport("RPT-001","PROJ-001",self.scope,
            "A verified registry record supports the stated finding",("FND-001",),
            "Primary-source desk research","Only the captured public registry record was used",
            "This does not establish current commercial activity or creditworthiness",
            "Use as a lead for further verification, not as a final supplier approval",
            "EMP-RESEARCHER","2026-11-28T12:00:00Z")
        self.service.create_report(_actor("EMP-RESEARCHER","p-research"),report,correlation_id="r10")
        self.service.review_report(_actor("EMP-RESEARCHER","p-research"),"RPT-001",correlation_id="r11")
        approved=self.service.approve_report(_actor("EMP-OWNER","p-owner"),"RPT-001",
            approval_ref="APR-OWNER-RPT-001",correlation_id="r12")
        return approved

    def test_source_policy_evidence_finding_and_report_require_separate_gates(self):
        report=self.prepare_report()
        self.assertEqual(report.status,ResearchStatus.APPROVED)
        read=self.service.read_report(_actor("EMP-STRATEGY","p-strategy"),"RPT-001",
            purpose="strategic_decision_support",correlation_id="r13")
        self.assertEqual(read.report_id,"RPT-001")
        self.assertEqual(self.audit.events[-1]["report_id"],"RPT-001")

    def test_high_confidence_finding_requires_primary_source_or_independent_corroboration(self):
        source=ResearchSource("SRC-002",self.scope,"Community discussion",
            ResearchSourceType.COMMUNITY,ResearchTrustTier.TIER_4,
            "https://community.example.invalid","Qualitative lead only","terms://community",
            "license://community","access://public","robots://manual","manual",5,
            "EMP-RESEARCHER","2026-11-28T09:00:00Z")
        self.service.create_source_draft(_actor("EMP-RESEARCHER","p-research"),source,correlation_id="s1")
        self.service.review_source(_actor("EMP-RESEARCHER","p-research"),"SRC-002",correlation_id="s2")
        self.service.approve_source(_actor("EMP-OWNER","p-owner"),"SRC-002",
            approval_ref="APR-OWNER-SRC-002",correlation_id="s3")
        project=ResearchProject("PROJ-002",self.scope,"Community signal research",
            "What are the reported issues?","Early lead discovery","Industrial inputs",
            "North Africa","2026-01-01","2026-11-28","Qualitative lead review",
            ("SRC-002",),"EMP-RESEARCHER","2026-11-28T09:30:00Z")
        self.service.create_project(_actor("EMP-RESEARCHER","p-research"),project,correlation_id="s4")
        self.service.activate_project(_actor("EMP-OWNER","p-owner"),"PROJ-002",
            approval_ref="APR-OWNER-PROJ-002",correlation_id="s5")
        evidence=ResearchEvidence("EVD-002","PROJ-002","SRC-002",self.scope,
            "https://community.example.invalid/thread/1","Community","User reports",
            "2026-11-01","2026-11-28T10:00:00Z","object://verified/evidence/002",
            "b"*64,"thread-v1","manual_reference_capture","EMP-RESEARCHER")
        self.service.capture_evidence(_actor("EMP-RESEARCHER","p-research"),evidence,correlation_id="s6")
        self.service.verify_evidence(_actor("EMP-RESEARCHER","p-research"),"EVD-002",correlation_id="s7")
        finding=ResearchFinding("FND-002","PROJ-002",self.scope,"A supplier is definitely insolvent",
            "credit_risk_claim",("EVD-002",),Decimal("0.95"),"Single community report",
            "Community report is unverified secondary signal","EMP-RESEARCHER","2026-11-28T11:00:00Z")
        with self.assertRaises(ResearchServiceError):
            self.service.create_finding(_actor("EMP-RESEARCHER","p-research"),finding,correlation_id="s8")


    def test_model_processing_transfer_requires_exact_d03_policy_and_verified_evidence(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        source = self.repo.get("source", "SRC-001")
        decision = self.service.authorize_model_processing_transfer(
            _actor("EMP-STRATEGY", "p-strategy"),
            source_id="SRC-001", source_version=source.version, scope=self.scope,
            project_id="PROJ-001",
            evidence_ids=("EVD-001",),
            evidence_versions=(self.repo.get("evidence", "EVD-001").version,),
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="model-transfer-1",
        )
        self.assertEqual(decision.disposition, ProviderTransferDisposition.ALLOW)
        self.assertEqual(self.service.model_processing_source_authorizer.project_id, "PROJ-001")
        self.assertEqual(
            self.service.model_processing_source_authorizer.project_version,
            self.repo.get("project", "PROJ-001").version,
        )
        self.assertEqual(self.service.model_processing_source_authorizer.evidence_ids, ("EVD-001",))
        self.assertEqual(
            self.service.model_processing_source_authorizer.evidence_versions,
            (self.repo.get("evidence", "EVD-001").version,),
        )
        self.assertEqual(
            self.audit.events[-1]["action"],
            "research.source.model_processing_transfer.authorized",
        )
        attestations = self.repo.list_for_scope("model_processing_attestation", self.scope)
        self.assertEqual(len(attestations), 1)
        attestation = attestations[0]
        self.assertEqual(attestation.authorization_ref, decision.authorization_ref)
        self.assertEqual(attestation.evidence_ids, ("EVD-001",))
        policy_receipt = self.service._verify_source_policy_receipt(
            source, purpose="model_processing",
        )
        self.assertTrue(ModelProcessingTransferAttestationVerifier.verify(
            attestation, decision, policy_receipt, now=self.service.clock(),
        ))
        with self.assertRaises(ResearchRecordConflict):
            self.repo.save(
                "model_processing_attestation",
                replace(attestation, attested_by_employee_id="EMP-OTHER"),
                expected_version=1,
            )

    def test_model_processing_attestation_revalidates_snapshot_lifecycle_and_attestation_time(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        source = self.repo.get("source", "SRC-001")
        evidence = self.repo.get("evidence", "EVD-001")
        authorization = self.service.authorize_model_processing_transfer(
            _actor("EMP-STRATEGY", "p-strategy"),
            source_id=source.source_id,
            source_version=source.version,
            scope=self.scope,
            project_id="PROJ-001",
            evidence_ids=(evidence.evidence_id,),
            evidence_versions=(evidence.version,),
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="model-transfer-lifecycle",
        )
        attestation = self.repo.list_for_scope(
            "model_processing_attestation", self.scope,
        )[0]
        receipt = self.service._verify_source_policy_receipt(
            source, purpose=MODEL_PROCESSING_PURPOSE,
        )
        self.assertTrue(ModelProcessingTransferAttestationVerifier.verify(
            attestation, authorization, receipt, now=self.service.clock(),
        ))

        changed_scope = Scope("GROUP-OTHER", company_id="CO-001", business_id="BUS-001")
        changed_snapshots = {
            "authorizer_id": "different-authorizer",
            "source_id": "SRC-OTHER",
            "source_version": authorization.source_version + 1,
            "scope": changed_scope,
            "project_id": "PROJ-OTHER",
            "project_version": authorization.project_version + 1,
            "evidence_ids": ("EVD-OTHER",),
            "evidence_versions": (authorization.evidence_versions[0] + 1,),
            "evidence_content_hashes": ("f" * 64,),
            "purpose": "different-purpose",
            "destination_class": "different-destination",
            "policy_verification_ref": "policy-verification:replaced",
            "issued_at": "2026-11-28T14:56:00Z",
            "expires_at": "2026-11-28T15:11:00Z",
        }
        for field_name, value in changed_snapshots.items():
            with self.subTest(snapshot_field=field_name):
                changed = replace(authorization, **{field_name: value})
                self.assertFalse(ModelProcessingTransferAttestationVerifier.verify(
                    attestation, changed, receipt, now=self.service.clock(),
                ))

        revoked_receipt = replace(
            receipt,
            terms_verification=PolicyVerification.UNKNOWN,
            terms_evidence_ref=None,
        )
        self.assertFalse(ModelProcessingTransferAttestationVerifier.verify(
            attestation, authorization, revoked_receipt, now=self.service.clock(),
        ))
        self.assertFalse(ModelProcessingTransferAttestationVerifier.verify(
            attestation, authorization, receipt, now="2026-11-28T15:10:01Z",
        ))

        with self.subTest(attestation_time="before_authorization"):
            before_issue = replace(attestation, attested_at="2026-11-28T14:54:59Z")
            self.assertFalse(ModelProcessingTransferAttestationVerifier.verify(
                before_issue, authorization, receipt, now=self.service.clock(),
            ))
        with self.subTest(attestation_time="after_current_time"):
            future_attestation = replace(attestation, attested_at="2026-11-28T15:00:01Z")
            self.assertFalse(ModelProcessingTransferAttestationVerifier.verify(
                future_attestation, authorization, receipt, now=self.service.clock(),
            ))

    def test_model_processing_transfer_rejects_authorizer_snapshot_drift_before_readback(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        source = self.repo.get("source", "SRC-001")
        evidence = self.repo.get("evidence", "EVD-001")
        expected = {
            "evidence_ids": ("EVD-OTHER",),
            "evidence_versions": (evidence.version + 1,),
            "evidence_content_hashes": ("f" * 64,),
            "project_id": "PROJ-OTHER",
            "project_version": self.repo.get("project", "PROJ-001").version + 1,
        }
        for field_name, wrong_value in expected.items():
            class MismatchedAuthorizer(_ModelProcessingAuthorizer):
                def authorize_model_processing_source(inner_self, *args, **kwargs):
                    decision = super(MismatchedAuthorizer, inner_self).authorize_model_processing_source(
                        *args, **kwargs,
                    )
                    return replace(decision, **{field_name: wrong_value})

            self.service.model_processing_source_authorizer = MismatchedAuthorizer()
            reads_before = len(self.service.document_storage_verifier.read_calls)
            audit_before = len(self.audit.events)
            with self.assertRaisesRegex(
                ResearchServiceError,
                "provider transfer is denied or unproven",
            ):
                self.service.read_model_processing_evidence_object(
                    _actor("EMP-STRATEGY", "p-strategy"),
                    evidence_id="EVD-001",
                    evidence_version=evidence.version,
                    source_id="SRC-001",
                    source_version=source.version,
                    project_id="PROJ-001",
                    scope=self.scope,
                    destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                    correlation_id="model-transfer-mismatch-" + field_name,
                )
            self.assertEqual(reads_before, len(self.service.document_storage_verifier.read_calls))
            self.assertEqual(audit_before, len(self.audit.events))

    def test_model_processing_batch_rejects_authorization_or_policy_expiry_mid_read(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        first = self.repo.get("evidence", "EVD-001")
        second = ResearchEvidence(
            "EVD-002", first.project_id, first.source_id, first.scope,
            first.source_url, first.publisher, first.title, first.published_at,
            first.retrieved_at, "object://verified/evidence/002",
            first.content_hash, first.source_version, first.extraction_method,
            "EMP-RESEARCHER",
        )
        self.service.capture_evidence(
            _actor("EMP-RESEARCHER", "p-research"), second,
            correlation_id="expiry-batch-capture",
        )
        self.service.verify_evidence(
            _actor("EMP-REVIEWER", "p-reviewer"), "EVD-002",
            correlation_id="expiry-batch-verify",
        )
        source = self.repo.get("source", "SRC-001")
        evidence_ids = ("EVD-001", "EVD-002")
        evidence_versions = tuple(
            self.repo.get("evidence", item).version for item in evidence_ids
        )

        class ShortLivedSourcePolicy(_SourcePolicy):
            def verify_source_policy(inner_self, *args, **kwargs):
                receipt = super(ShortLivedSourcePolicy, inner_self).verify_source_policy(
                    *args, **kwargs,
                )
                return replace(receipt, expires_at="2026-11-28T15:05:00Z")

        for expiry_kind, after_first_read in (
            ("authorization", "2026-11-28T15:11:00Z"),
            ("policy_receipt", "2026-11-28T15:06:00Z"),
        ):
            with self.subTest(expiry_kind=expiry_kind):
                clock_value = ["2026-11-28T15:00:00Z"]
                self.service.clock = lambda: clock_value[0]
                self.service.source_policy_verifier = (
                    ShortLivedSourcePolicy()
                    if expiry_kind == "policy_receipt" else _SourcePolicy()
                )

                class ExpiringDocumentStorage(_DocumentStorage):
                    def read_evidence_object(inner_self, ref, *, scope):
                        content = super(ExpiringDocumentStorage, inner_self).read_evidence_object(
                            ref, scope=scope,
                        )
                        if len(inner_self.read_calls) == 1:
                            clock_value[0] = after_first_read
                        return content

                storage = ExpiringDocumentStorage()
                self.service.document_storage_verifier = storage
                audit_start = len(self.audit.events)
                with self.assertRaisesRegex(
                    ResearchServiceError,
                    "expired during evidence read-back",
                ):
                    self.service.read_model_processing_evidence_objects(
                        _actor("EMP-STRATEGY", "p-strategy"),
                        evidence_ids=evidence_ids,
                        evidence_versions=evidence_versions,
                        source_id="SRC-001",
                        source_version=source.version,
                        project_id="PROJ-001",
                        scope=self.scope,
                        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                        correlation_id="model-transfer-expiry-" + expiry_kind,
                    )
                self.assertEqual(
                    1, len(storage.read_calls),
                    "the second object must not be read after the first read expires the authorization",
                )
                new_actions = [
                    event["action"] for event in self.audit.events[audit_start:]
                ]
                self.assertEqual(
                    ["research.source.model_processing_transfer.authorized"],
                    new_actions,
                    "no evidence read-back receipt/audit may be emitted after expiry",
                )

    def test_model_processing_evidence_readback_hashes_actual_d03_bytes(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        source = self.repo.get("source", "SRC-001")
        receipt = self.service.read_model_processing_evidence_object(
            _actor("EMP-STRATEGY", "p-strategy"),
            evidence_id="EVD-001", evidence_version=self.repo.get("evidence", "EVD-001").version,
            source_id="SRC-001", source_version=source.version, project_id="PROJ-001",
            scope=self.scope,
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="model-evidence-readback-1",
        )
        self.assertEqual(receipt.evidence_id, "EVD-001")
        self.assertEqual(receipt.project_id, "PROJ-001")
        self.assertEqual(receipt.source_record_version, source.version)
        self.assertEqual(receipt.size_bytes, len(self.service.document_storage_verifier.payload))
        self.assertEqual(
            receipt.content_hash,
            hashlib.sha256(self.service.document_storage_verifier.payload).hexdigest(),
        )
        self.assertEqual(receipt.policy_verification_ref, "policy-verification:SRC-001")
        self.assertEqual(receipt.transfer_authorization_ref, "transfer:SRC-001")
        self.assertEqual(receipt.purpose, "model_processing")
        self.assertEqual(receipt.destination_class, UNPAID_EXTERNAL_MODEL_DESTINATION)
        self.assertEqual(
            self.audit.events[-1]["action"],
            "research.evidence.object.read_back_verified",
        )

    def test_foundation_scoped_evidence_reader_composes_with_d03_readback(self):
        self.prepare_report()
        payload = self.service.document_storage_verifier.payload
        content_store = InMemoryEvidenceContentStore()
        storage_key = "evidence/foundation-d03-001"
        metadata = content_store.put_scoped(
            "business:" + self.scope.business_id, storage_key, payload,
        )
        foundation_business = Business(
            self.scope.business_id, self.scope.group_id, self.scope.company_id,
            "Synthetic D03 Business",
        )
        foundation_record = EvidenceRecord(
            evidence_id="FOUNDATION-EVD-001",
            evidence_ref="object://verified/evidence/001",
            resource_type="business",
            resource_id=self.scope.business_id,
            filename="source-record.pdf",
            declared_media_type="application/pdf",
            size_bytes=metadata.size_bytes,
            sha256=metadata.sha256,
            storage_key=storage_key,
            uploaded_by="EMP-RESEARCHER",
            status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-11-28T10:00:00Z",
            verified_at="2026-11-28T10:05:00Z",
        )

        class FoundationReadRepository:
            def get_business(inner, business_id):
                return foundation_business if business_id == foundation_business.business_id else None

            def get_evidence_record_by_ref(inner, evidence_ref):
                return foundation_record if evidence_ref == foundation_record.evidence_ref else None

        reader = FoundationBusinessEvidenceObjectReader(
            repository=FoundationReadRepository(), content_store=content_store,
        )
        self.service.document_storage_verifier = reader
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        source = self.repo.get("source", "SRC-001")
        receipt = self.service.read_model_processing_evidence_object(
            _actor("EMP-STRATEGY", "p-strategy"),
            evidence_id="EVD-001",
            evidence_version=self.repo.get("evidence", "EVD-001").version,
            source_id="SRC-001",
            source_version=source.version,
            project_id="PROJ-001",
            scope=self.scope,
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="foundation-evidence-d03-readback",
        )
        self.assertEqual(receipt.verifier_id, reader.verifier_id)
        self.assertEqual(receipt.content_hash, metadata.sha256)
        self.assertEqual(receipt.size_bytes, metadata.size_bytes)
        self.assertEqual(receipt.document_ref, foundation_record.evidence_ref)

    def test_model_processing_batch_readback_uses_one_exact_transfer_decision(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        first = self.repo.get("evidence", "EVD-001")
        second = ResearchEvidence(
            "EVD-002", first.project_id, first.source_id, first.scope,
            first.source_url, first.publisher, first.title, first.published_at,
            first.retrieved_at, "object://verified/evidence/002",
            first.content_hash, first.source_version, first.extraction_method,
            "EMP-RESEARCHER",
        )
        self.service.capture_evidence(
            _actor("EMP-RESEARCHER", "p-research"), second, correlation_id="batch-capture",
        )
        self.service.verify_evidence(
            _actor("EMP-REVIEWER", "p-reviewer"), "EVD-002", correlation_id="batch-verify",
        )
        source = self.repo.get("source", "SRC-001")
        evidence_ids = ("EVD-001", "EVD-002")
        versions = tuple(self.repo.get("evidence", item).version for item in evidence_ids)
        receipts = self.service.read_model_processing_evidence_objects(
            _actor("EMP-STRATEGY", "p-strategy"),
            evidence_ids=evidence_ids,
            evidence_versions=versions,
            source_id="SRC-001",
            source_version=source.version,
            project_id="PROJ-001",
            scope=self.scope,
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="model-evidence-batch-readback",
        )
        self.assertEqual(tuple(item.evidence_id for item in receipts), evidence_ids)
        self.assertEqual(
            len({item.transfer_authorization_ref for item in receipts}), 1,
        )
        self.assertEqual(
            len({item.policy_verification_ref for item in receipts}), 1,
        )
        self.assertEqual(
            self.service.model_processing_source_authorizer.evidence_ids,
            evidence_ids,
        )

    def test_model_processing_evidence_readback_rejects_changed_bytes(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        self.service.document_storage_verifier.payload = b"changed bytes do not match D03 evidence hash"
        source = self.repo.get("source", "SRC-001")
        with self.assertRaises(ResearchServiceError):
            self.service.read_model_processing_evidence_object(
                _actor("EMP-STRATEGY", "p-strategy"),
                evidence_id="EVD-001", evidence_version=self.repo.get("evidence", "EVD-001").version,
                source_id="SRC-001", source_version=source.version, project_id="PROJ-001",
                scope=self.scope,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id="model-evidence-readback-mismatch",
            )

    def test_model_processing_evidence_readback_rejects_stale_evidence_version(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        source = self.repo.get("source", "SRC-001")
        evidence = self.repo.get("evidence", "EVD-001")
        with self.assertRaises(ResearchServiceError):
            self.service.read_model_processing_evidence_object(
                _actor("EMP-STRATEGY", "p-strategy"),
                evidence_id="EVD-001", evidence_version=evidence.version + 1,
                source_id="SRC-001", source_version=source.version,
                project_id="PROJ-001", scope=self.scope,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id="model-evidence-readback-stale-version",
            )

    def test_model_processing_evidence_readback_fails_closed_without_byte_reader(self):
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
        self.service.document_storage_verifier = object()
        source = self.repo.get("source", "SRC-001")
        with self.assertRaises(ResearchServiceError):
            self.service.read_model_processing_evidence_object(
                _actor("EMP-STRATEGY", "p-strategy"),
                evidence_id="EVD-001", evidence_version=self.repo.get("evidence", "EVD-001").version,
                source_id="SRC-001", source_version=source.version, project_id="PROJ-001",
                scope=self.scope,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id="model-evidence-readback-no-reader",
            )

    def test_model_processing_transfer_fails_closed_without_dedicated_authorizer(self):
        self.prepare_report()
        source = self.repo.get("source", "SRC-001")
        with self.assertRaises(ResearchServiceError):
            self.service.authorize_model_processing_transfer(
                _actor("EMP-STRATEGY", "p-strategy"),
                source_id="SRC-001", source_version=source.version,
                project_id="PROJ-001", scope=self.scope,
                evidence_ids=("EVD-001",),
                evidence_versions=(self.repo.get("evidence", "EVD-001").version,),
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id="model-transfer-denied",
            )


if __name__=="__main__":
    unittest.main()


_POSTGRES_DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")


@unittest.skipUnless(_POSTGRES_DSN and psycopg, "requires disposable PostgreSQL and AI_GROUP_POSTGRES_DSN")
class PostgreSQLResearchIntelligenceAcceptanceTests(ResearchIntelligenceAcceptanceTests):
    """Run the complete D03 service workflow against the PostgreSQL adapter."""

    def setUp(self):
        self.schema = "d03_service_" + uuid4().hex
        with psycopg.connect(_POSTGRES_DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.db = psycopg.connect(_POSTGRES_DSN)
        self.db.execute(f'SET search_path TO "{self.schema}"')
        self.db.commit()
        migration = apply_research_postgres_migrations(self.db)
        if migration.current_version != 1:
            raise AssertionError("D03 PostgreSQL service schema migration was not applied")
        verified = verify_research_postgres_migrations(self.db)
        if verified.current_version != 1:
            raise AssertionError("D03 PostgreSQL service schema migration did not verify")
        self.db.autocommit = True
        self.scope = Scope("GROUP-001", company_id="CO-001", business_id="BUS-001")
        self.repo = PostgreSQLResearchRepository(self.db)
        self.audit = _Audit()
        self.service = ResearchIntelligenceApplicationService(
            context_verifier=_Context(), authorizer=_Authorizer(), source_policy_verifier=_SourcePolicy(),
            evidence_capture_verifier=_Capture(), document_storage_verifier=_DocumentStorage(),
            qualified_reviewer=_Qualified(), finding_verifier=_FindingVerifier(),
            report_verifier=_ReportVerifier(), approval_verifier=_Approval(),
            repository=self.repo, audit_sink=self.audit, transaction_context=lambda: self.db.transaction(),
            permission_refs={key: "p." + key for key in (
                "source.create", "source.review", "source.approve", "project.create", "project.activate",
                "evidence.capture", "evidence.verify", "finding.create", "finding.review",
                "report.create", "report.review", "report.approve", "research.read")},
            clock=lambda: "2026-11-28T15:00:00Z",
        )

    def test_postgres_d03_readback_uses_foundation_business_evidence_reader(self):
        payload = b"Foundation-owned evidence bytes read by the D03 PostgreSQL service"
        content_store = InMemoryEvidenceContentStore()
        storage_key = "evidence/d03-foundation-readback-001"
        metadata = content_store.put_scoped(
            "business:BUS-001", storage_key, payload,
        )
        evidence_record = EvidenceRecord(
            evidence_id="FOUNDATION-EVD-D03-001",
            evidence_ref="object://verified/evidence/001",
            resource_type="business",
            resource_id="BUS-001",
            filename="official-registry-record.pdf",
            declared_media_type="application/pdf",
            size_bytes=metadata.size_bytes,
            sha256=metadata.sha256,
            storage_key=storage_key,
            uploaded_by="EMP-RESEARCHER",
            status=EvidenceStatus.INTEGRITY_VERIFIED,
            created_at="2026-11-28T10:00:00Z",
            verified_at="2026-11-28T10:05:00Z",
        )
        business = Business("BUS-001", "GROUP-001", "CO-001", "Synthetic D03 Business")

        class FoundationMetadataReader:
            def get_business(self, business_id):
                return business if business_id == business.business_id else None

            def get_evidence_record_by_ref(self, evidence_ref):
                return evidence_record if evidence_ref == evidence_record.evidence_ref else None

        foundation_reader = FoundationBusinessEvidenceObjectReader(
            repository=FoundationMetadataReader(),
            content_store=content_store,
        )

        class D03DocumentStoragePort:
            verifier_id = foundation_reader.verifier_id

            def __init__(self):
                self.payload = payload

            def verify_evidence_object(self, document_ref, *, content_hash, scope):
                return foundation_reader.verify_evidence_object(
                    document_ref, content_hash=content_hash, scope=scope,
                )

            def read_evidence_object(self, document_ref, *, scope):
                return foundation_reader.read_evidence_object(document_ref, scope=scope)

        self.service.document_storage_verifier = D03DocumentStoragePort()
        self.prepare_report()
        self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
        self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()

        source = self.repo.get("source", "SRC-001")
        evidence = self.repo.get("evidence", "EVD-001")
        receipt = self.service.read_model_processing_evidence_object(
            _actor("EMP-STRATEGY", "p-strategy"),
            evidence_id=evidence.evidence_id,
            evidence_version=evidence.version,
            source_id=source.source_id,
            source_version=source.version,
            project_id=evidence.project_id,
            scope=self.scope,
            destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
            correlation_id="d03-foundation-postgres-readback-1",
        )

        self.assertEqual(receipt.evidence_id, evidence.evidence_id)
        self.assertEqual(receipt.document_ref, evidence_record.evidence_ref)
        self.assertEqual(receipt.content_hash, metadata.sha256)
        self.assertEqual(receipt.size_bytes, len(payload))
        self.assertEqual(receipt.verifier_id, FoundationBusinessEvidenceObjectReader.verifier_id)
        self.assertEqual(receipt.scope, self.scope)
        self.assertEqual(receipt.purpose, "model_processing")
        self.assertEqual(receipt.destination_class, UNPAID_EXTERNAL_MODEL_DESTINATION)

    def test_postgres_d03_service_reads_evidence_from_foundation_postgres_registry(self):
        foundation_schema = "foundation_d03_e2e_" + uuid4().hex
        foundation_connection = psycopg.connect(_POSTGRES_DSN)
        foundation_connection.execute(f'CREATE SCHEMA "{foundation_schema}"')
        foundation_connection.execute(f'SET search_path TO "{foundation_schema}"')
        foundation_connection.commit()
        try:
            foundation_repository = PostgreSQLFoundationWorkforceRepository(foundation_connection)
            foundation_connection.autocommit = True
            with foundation_connection.transaction():
                foundation_repository.add_group(Group("GROUP-001", "D03 E2E Group"))
                foundation_repository.add_company(Company(
                    "CO-001", "GROUP-001", "D03 E2E Company", "active",
                ))
                foundation_repository.add_business(Business(
                    "BUS-001", "GROUP-001", "CO-001", "D03 E2E Business", "active",
                ))
                foundation_repository.add_employee(Employee("EMP-RESEARCHER", "D03 Evidence Uploader"))

            import tempfile
            evidence_directory = tempfile.TemporaryDirectory(prefix="tia-foundation-evidence-")
            content_store = FileSystemEvidenceContentStore(evidence_directory.name)
            registry = EvidenceRegistryService(foundation_repository, content_store)
            payload = b"Foundation PostgreSQL registry evidence bytes for D03 read-back"
            foundation_record = registry.register(
                evidence_id="FOUNDATION-EVD-D03-PG-001",
                resource_type="business",
                resource_id="BUS-001",
                filename="official-registry-record.pdf",
                declared_media_type="application/pdf",
                content=payload,
                uploaded_by="EMP-RESEARCHER",
            )
            verified_record = registry.verify_integrity(
                foundation_record.evidence_id, actor_id="EMP-RESEARCHER",
            )
            # Simulate process/store recreation: Foundation metadata remains in
            # PostgreSQL while content is recovered from the durable filesystem
            # adapter, not an in-memory object map.
            content_store.close()
            content_store = FileSystemEvidenceContentStore(evidence_directory.name)
            self.assertEqual(
                content_store.get_scoped(
                    "business:BUS-001", verified_record.storage_key,
                ),
                payload,
            )
            foundation_reader = FoundationBusinessEvidenceObjectReader(
                repository=foundation_repository,
                content_store=content_store,
            )

            class D03DocumentStoragePort:
                verifier_id = foundation_reader.verifier_id

                def __init__(self):
                    self.payload = payload

                def verify_evidence_object(self, document_ref, *, content_hash, scope):
                    return foundation_reader.verify_evidence_object(
                        document_ref, content_hash=content_hash, scope=scope,
                    )

                def read_evidence_object(self, document_ref, *, scope):
                    return foundation_reader.read_evidence_object(document_ref, scope=scope)

            self.service.document_storage_verifier = D03DocumentStoragePort()
            self.prepare_report(evidence_document_ref=verified_record.evidence_ref)
            self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
            self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()
            source = self.repo.get("source", "SRC-001")
            evidence = self.repo.get("evidence", "EVD-001")
            receipt = self.service.read_model_processing_evidence_object(
                _actor("EMP-STRATEGY", "p-strategy"),
                evidence_id=evidence.evidence_id,
                evidence_version=evidence.version,
                source_id=source.source_id,
                source_version=source.version,
                project_id=evidence.project_id,
                scope=self.scope,
                destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                correlation_id="d03-foundation-postgres-e2e-1",
            )

            self.assertEqual(
                foundation_repository.get_evidence_record_by_ref(verified_record.evidence_ref),
                verified_record,
            )
            self.assertEqual(receipt.evidence_id, evidence.evidence_id)
            self.assertEqual(receipt.document_ref, verified_record.evidence_ref)
            self.assertEqual(receipt.content_hash, verified_record.sha256)
            self.assertEqual(receipt.size_bytes, verified_record.size_bytes)
            self.assertEqual(receipt.verifier_id, FoundationBusinessEvidenceObjectReader.verifier_id)
            self.assertEqual(receipt.scope, self.scope)
        finally:
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{foundation_schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()

    def test_authenticated_tia_d03_reader_uses_real_d03_and_foundation_postgres(self):
        from tia.agents.postgres_authenticated_d03_intake_reader import (
            build_postgres_authenticated_d03_task_provenance_reader,
        )
        from tia.evidence.models import EvidenceItem, EvidencePolarity
        from tia.intake.models import (
            HypothesisKind, IntakeOriginKind, IntakeSignalKind, IntakeSignalStatus,
            SignalHypothesis, TIAIntakeSignal,
        )
        from tia.research_integration.link_models import ResearchProjectLink
        from tia.requests.models import BuyerMode, ProductRequirements, TradeRequest

        foundation_schema = "foundation_tia_d03_" + uuid4().hex
        foundation_connection = psycopg.connect(_POSTGRES_DSN)
        foundation_connection.execute(f'CREATE SCHEMA "{foundation_schema}"')
        foundation_connection.execute(f'SET search_path TO "{foundation_schema}"')
        foundation_connection.commit()
        try:
            foundation_repository = PostgreSQLFoundationWorkforceRepository(foundation_connection)
            foundation_connection.autocommit = True
            with foundation_connection.transaction():
                foundation_repository.add_group(Group("GROUP-001", "TIA D03 Group"))
                foundation_repository.add_company(Company(
                    "CO-001", "GROUP-001", "TIA D03 Company", "active",
                ))
                foundation_repository.add_business(Business(
                    "BUS-001", "GROUP-001", "CO-001", "TIA D03 Business", "active",
                ))
                foundation_repository.add_employee(Employee("EMP-RESEARCHER", "Evidence Uploader"))

            import tempfile
            evidence_directory = tempfile.TemporaryDirectory(prefix="tia-authenticated-foundation-evidence-")
            content_store = FileSystemEvidenceContentStore(evidence_directory.name)
            registry = EvidenceRegistryService(foundation_repository, content_store)
            payload = b"Foundation PostgreSQL evidence for authenticated TIA D03 provenance"
            foundation_record = registry.register(
                evidence_id="FOUNDATION-EVD-TIA-D03-001",
                resource_type="business",
                resource_id="BUS-001",
                filename="official-source.pdf",
                declared_media_type="application/pdf",
                content=payload,
                uploaded_by="EMP-RESEARCHER",
            )
            verified_record = registry.verify_integrity(
                foundation_record.evidence_id, actor_id="EMP-RESEARCHER",
            )
            # Recreate the filesystem adapter before the authenticated Intake
            # host invokes D03 read-back; the exact evidence bytes must survive.
            content_store.close()
            content_store = FileSystemEvidenceContentStore(evidence_directory.name)
            self.assertEqual(
                content_store.get_scoped(
                    "business:BUS-001", verified_record.storage_key,
                ),
                payload,
            )
            foundation_reader = FoundationBusinessEvidenceObjectReader(
                repository=foundation_repository, content_store=content_store,
            )

            class D03DocumentStoragePort:
                verifier_id = foundation_reader.verifier_id

                def __init__(self):
                    self.payload = payload

                def verify_evidence_object(self, document_ref, *, content_hash, scope):
                    return foundation_reader.verify_evidence_object(
                        document_ref, content_hash=content_hash, scope=scope,
                    )

                def read_evidence_object(self, document_ref, *, scope):
                    return foundation_reader.read_evidence_object(document_ref, scope=scope)

            self.service.document_storage_verifier = D03DocumentStoragePort()
            self.prepare_report(evidence_document_ref=verified_record.evidence_ref)
            self.service.model_processing_transfer_permission_ref = "p.model_processing_transfer"
            self.service.model_processing_source_authorizer = _ModelProcessingAuthorizer()

            request_id = "REQ-TIA-D03-PG-001"
            project = self.repo.get("project", "PROJ-001")
            request = TradeRequest(
                request_id=request_id,
                scope=self.scope,
                title="Industrial pump sourcing",
                buyer_mode=BuyerMode.BUYER_FIRST,
                product=ProductRequirements("Industrial pump"),
                target_countries=("EG",),
                created_by="EMP-RESEARCHER",
                created_at="2026-11-28T10:00:00Z",
                updated_at="2026-11-28T10:00:00Z",
            )
            link = ResearchProjectLink(
                link_id="LINK-TIA-D03-PG-001",
                request_id=request_id,
                request_version=request.version,
                project_id=project.project_id,
                project_version=project.version,
                scope=self.scope,
                created_by="EMP-RESEARCHER",
                created_at="2026-11-28T10:10:00Z",
            )
            signal = TIAIntakeSignal(
                signal_id="SIG-TIA-D03-PG-001",
                scope=self.scope,
                kind=IntakeSignalKind.CAPABILITY,
                origin_kind=IntakeOriginKind.PUBLIC_SOURCE,
                origin_reference="https://registry.example.invalid/entity/001",
                title="Official registry capability",
                statement="The source records the entity capability.",
                captured_by="EMP-RESEARCHER",
                captured_at="2026-11-28T10:15:00Z",
                source_evidence_ids=("TIA-EVD-TIA-D03-PG-001",),
                hypotheses=(SignalHypothesis(
                    hypothesis_id="HYP-TIA-D03-PG-001",
                    kind=HypothesisKind.OTHER,
                    statement="The source may support the recorded capability claim.",
                    evidence_ids=("TIA-EVD-TIA-D03-PG-001",),
                ),),
                status=IntakeSignalStatus.RESEARCH,
            )
            tia_evidence = EvidenceItem(
                evidence_id="TIA-EVD-TIA-D03-PG-001",
                scope=self.scope,
                subject_type="intake_signal",
                subject_id=signal.signal_id,
                claim_key="capability",
                source_url="https://registry.example.invalid/entity/001",
                source_name="Official registry",
                collected_at="2026-11-28T10:15:00Z",
                observation="Official registry record for the entity.",
                polarity=EvidencePolarity.SUPPORTS,
            )
            from tia.intake.postgres_repository import (
                PostgreSQLIntakeSignalRepository, POSTGRES_INTAKE_SIGNAL_MIGRATIONS,
            )
            from tia.agents.postgres_intake_payload_mapping import (
                PostgreSQLIntakePayloadMappingRepository,
                POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
            )
            from tia.agents.task_payload_intake_planner import IntakePayloadFieldMappingProposal
            from tia.application import TIAApplication
            from tia.requests.postgres_repository import (
                PostgreSQLTradeRequestRepository, TRADE_REQUEST_POSTGRES_MIGRATIONS,
            )
            from tia.evidence.postgres_repository import (
                PostgreSQLTIAEvidenceRepository, TIA_EVIDENCE_POSTGRES_MIGRATIONS,
            )
            from tia.research_integration.postgres_link_repository import (
                PostgreSQLResearchProjectLinkRepository, TIA_D03_LINK_POSTGRES_MIGRATIONS,
            )
            tia_schema = "tia_authenticated_d03_" + uuid4().hex
            tia_connection = psycopg.connect(_POSTGRES_DSN)
            tia_connection.execute(f'CREATE SCHEMA "{tia_schema}"')
            tia_connection.execute(f'SET search_path TO "{tia_schema}"')
            tia_connection.commit()
            try:
                for migrations in (
                    POSTGRES_INTAKE_SIGNAL_MIGRATIONS,
                    TRADE_REQUEST_POSTGRES_MIGRATIONS,
                    POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS,
                    TIA_EVIDENCE_POSTGRES_MIGRATIONS,
                    TIA_D03_LINK_POSTGRES_MIGRATIONS,
                ):
                    for migration in migrations:
                        for statement in migration.statements:
                            tia_connection.execute(statement)
                tia_connection.commit()

                intake_repository = PostgreSQLIntakeSignalRepository(tia_connection)
                mapping_repository = PostgreSQLIntakePayloadMappingRepository(tia_connection)
                request_repository = PostgreSQLTradeRequestRepository(tia_connection)
                link_repository = PostgreSQLResearchProjectLinkRepository(tia_connection)
                tia_evidence_repository = PostgreSQLTIAEvidenceRepository(tia_connection)

                intake_repository.create(signal)
                request_repository.create(request)
                link_repository.create(link)
                tia_evidence_repository.add_evidence(tia_evidence)
                reader = build_postgres_authenticated_d03_task_provenance_reader(
                    trade_requests=request_repository,
                    project_links=link_repository,
                    tia_evidence=tia_evidence_repository,
                    research_application_service=self.service,
                )
                context = _actor("EMP-STRATEGY", "p-strategy")
                class MappingFoundation:
                    scope = self.scope

                    def check_scope_access_for_protected_operation_as(self, trusted_context, *, permission, scope):
                        if permission != "tia.intake.payload_mapping.write" or scope != self.scope:
                            raise PermissionError("mapping write denied")
                        return trusted_context.principal.employee_id

                class MappingActorKindResolver:
                    def resolve_actor_kind(self, trusted_context):
                        return "employee"

                mapping_application = TIAApplication(
                    MappingFoundation(),
                    trade_requests=request_repository,
                    counterparties=object(),
                    evidence=tia_evidence_repository,
                    discovery=object(),
                    verification=object(),
                    website_inspection=object(),
                    intake_signals=intake_repository,
                    intake_payload_mappings=mapping_repository,
                    intake_provenance_reader=reader,
                    intake_mapping_actor_kind_resolver=MappingActorKindResolver(),
                )
                mapping_outcome = mapping_application.create_intake_payload_mapping_set_as(
                    context,
                    signal_id=signal.signal_id,
                    request_id=request_id,
                    expected_signal_version=signal.version,
                    expected_request_version=request.version,
                    task_payload={"product": signal.title},
                    field_mappings=(
                        IntakePayloadFieldMappingProposal(
                            payload_path="/product",
                            hypothesis_id="HYP-TIA-D03-PG-001",
                            tia_evidence_ids=(tia_evidence.evidence_id,),
                            d03_evidence_ids=("EVD-001",),
                        ),
                    ),
                    idempotency_key="tia-d03-pg-mapping-1",
                )
                # This D03 read-back test isolates the byte-integrity path. The
                # typed relay's exact append/read-back lifecycle is covered by
                # the dedicated PostgreSQL mapping-relay integration test.
                with tia_connection.transaction():
                    with tia_connection.cursor() as cur:
                        cur.execute(
                            """UPDATE tia_intake_payload_mapping_audit_outbox
                                  SET delivery_state='DELIVERED',
                                      foundation_event_id=source_event_id,
                                      delivered_at=%s
                                WHERE outbox_id=%s""",
                            ("2026-11-28T10:20:00Z", mapping_outcome.mapping_set_id),
                        )
                packet = reader.load_provenance_packet(context, signal, request_id)
                approved_sources = reader.load_current_approved_sources(context, packet)
                readback_ok = reader.verify_evidence_readback(context, packet, approved_sources)

                # Exercise Foundation's exact-scope and byte-integrity failures
                # against the same filesystem-backed evidence object used by the
                # authenticated Intake → D03 → task/provenance journey.
                from group_operating_systems.research.foundation_evidence_storage import (
                    FoundationEvidenceReadBackError,
                )
                wrong_scope = Scope(
                    "GROUP-001", company_id="CO-001", business_id="BUS-OUT-OF-SCOPE",
                )
                self.assertFalse(foundation_reader.verify_evidence_object(
                    verified_record.evidence_ref,
                    content_hash=verified_record.sha256,
                    scope=wrong_scope,
                ))
                with self.assertRaises(FoundationEvidenceReadBackError):
                    foundation_reader.read_evidence_object(
                        verified_record.evidence_ref, scope=wrong_scope,
                    )

                # Missing object and tampered bytes must fail closed. Restore the
                # exact original bytes before the positive authenticated enqueue.
                content_store.delete_scoped("business:BUS-001", verified_record.storage_key)
                self.assertFalse(foundation_reader.verify_evidence_object(
                    verified_record.evidence_ref,
                    content_hash=verified_record.sha256,
                    scope=self.scope,
                ))
                with self.assertRaises(FoundationEvidenceReadBackError):
                    foundation_reader.read_evidence_object(
                        verified_record.evidence_ref, scope=self.scope,
                    )
                content_store.put_scoped(
                    "business:BUS-001", verified_record.storage_key, b"tampered evidence bytes",
                )
                self.assertFalse(foundation_reader.verify_evidence_object(
                    verified_record.evidence_ref,
                    content_hash=verified_record.sha256,
                    scope=self.scope,
                ))
                with self.assertRaises(FoundationEvidenceReadBackError):
                    foundation_reader.read_evidence_object(
                        verified_record.evidence_ref, scope=self.scope,
                    )
                content_store.delete_scoped("business:BUS-001", verified_record.storage_key)
                content_store.put_scoped(
                    "business:BUS-001", verified_record.storage_key, payload,
                )
                readback_ok = reader.verify_evidence_readback(context, packet, approved_sources)

                self.assertTrue(packet.assembled)
                self.assertEqual(packet.project_id, project.project_id)
                self.assertEqual(
                    {item.evidence_id for item in packet.source_links[0].d03_evidence},
                    {"EVD-001"},
                )
                self.assertEqual(
                    {item.source_id for item in approved_sources},
                    {"SRC-001"},
                )
                self.assertTrue(readback_ok)

                # Bind the exact authenticated TIA -> D03 provenance packet to
                # one persisted transfer attestation and Foundation byte-read receipt.
                d03_source = self.repo.get("source", "SRC-001")
                d03_evidence = self.repo.get("evidence", "EVD-001")
                transfer_receipts = self.service.read_model_processing_evidence_objects(
                    context,
                    evidence_ids=(d03_evidence.evidence_id,),
                    evidence_versions=(d03_evidence.version,),
                    source_id=d03_source.source_id,
                    source_version=d03_source.version,
                    project_id=project.project_id,
                    scope=self.scope,
                    destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                    correlation_id="tia-d03-postgres-attestation-readback-001",
                )
                self.assertEqual(len(transfer_receipts), 1)
                byte_receipt = transfer_receipts[0]
                attestations = self.repo.list_for_scope(
                    "model_processing_attestation", self.scope,
                )
                matching_attestations = [
                    item for item in attestations
                    if item.correlation_id == "tia-d03-postgres-attestation-readback-001"
                ]
                self.assertEqual(len(matching_attestations), 1)
                attestation = matching_attestations[0]
                self.assertEqual(attestation.source_id, d03_source.source_id)
                self.assertEqual(attestation.source_version, d03_source.version)
                self.assertEqual(attestation.project_id, project.project_id)
                self.assertEqual(attestation.project_version, project.version)
                self.assertEqual(attestation.evidence_ids, (d03_evidence.evidence_id,))
                self.assertEqual(attestation.evidence_versions, (d03_evidence.version,))
                self.assertEqual(
                    attestation.evidence_content_hashes,
                    (d03_evidence.content_hash.removeprefix("sha256:"),),
                )
                self.assertEqual(byte_receipt.document_ref, verified_record.evidence_ref)
                self.assertEqual(byte_receipt.content_hash, verified_record.sha256)
                self.assertEqual(byte_receipt.size_bytes, verified_record.size_bytes)
                self.assertEqual(byte_receipt.transfer_authorization_ref, attestation.authorization_ref)
                self.assertEqual(byte_receipt.policy_verification_ref, attestation.policy_verification_ref)
                self.assertTrue(ModelProcessingTransferAttestationVerifier.verify_read_receipt(
                    attestation, byte_receipt, now=self.service.clock(),
                ))

                # Replaying the same exact read identity is idempotent: the same
                # immutable attestation remains, while a fresh receipt is returned.
                attestations_before_retry = self.repo.list_for_scope(
                    "model_processing_attestation", self.scope,
                )
                repeated_receipt = self.service.read_model_processing_evidence_objects(
                    context,
                    evidence_ids=(d03_evidence.evidence_id,),
                    evidence_versions=(d03_evidence.version,),
                    source_id=d03_source.source_id,
                    source_version=d03_source.version,
                    project_id=project.project_id,
                    scope=self.scope,
                    destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
                    correlation_id="tia-d03-postgres-attestation-readback-001",
                )[0]
                self.assertTrue(ModelProcessingTransferAttestationVerifier.verify_read_receipt(
                    attestation, repeated_receipt, now=self.service.clock(),
                ))
                self.assertEqual(
                    self.repo.list_for_scope("model_processing_attestation", self.scope),
                    attestations_before_retry,
                )

                invalid_receipts = {
                    "evidence_version": replace(byte_receipt, evidence_version=byte_receipt.evidence_version + 1),
                    "source_version": replace(byte_receipt, source_record_version=byte_receipt.source_record_version + 1),
                    "project": replace(byte_receipt, project_id="PROJ-OTHER"),
                    "scope": replace(byte_receipt, scope=Scope(
                        "GROUP-OTHER", company_id="CO-001", business_id="BUS-001",
                    )),
                    "content_hash": replace(byte_receipt, content_hash="f" * 64),
                    "authorization": replace(byte_receipt, transfer_authorization_ref="transfer:OTHER"),
                    "policy": replace(byte_receipt, policy_verification_ref="policy-verification:OTHER"),
                    "purpose": replace(byte_receipt, purpose="different-purpose"),
                    "destination": replace(byte_receipt, destination_class="different-destination"),
                    "before_issue": replace(byte_receipt, verified_at="2026-11-28T14:54:59Z"),
                    "after_expiry": replace(byte_receipt, verified_at="2026-11-28T15:10:01Z"),
                    "future": replace(byte_receipt, verified_at="2026-11-28T15:00:01Z"),
                }
                for receipt_case, invalid_receipt in invalid_receipts.items():
                    with self.subTest(receipt_case=receipt_case):
                        self.assertFalse(ModelProcessingTransferAttestationVerifier.verify_read_receipt(
                            attestation, invalid_receipt, now=self.service.clock(),
                        ))

                self.assertEqual(
                    foundation_repository.get_evidence_record_by_ref(verified_record.evidence_ref),
                    verified_record,
                )
                self.assertIs(request_repository.connection, tia_connection)
                self.assertIs(link_repository.connection, tia_connection)
                self.assertIs(tia_evidence_repository.connection, tia_connection)

                # Compose the authenticated host with the real PostgreSQL TIA
                # repositories, D03 service/read-back adapter and atomic task+plan
                # store. TIA owns the task tables on the same caller connection;
                # D03 and Foundation remain separate authoritative domains.
                from pathlib import Path
                from contextlib import contextmanager
                from datetime import datetime, timedelta, timezone
                from group_foundation.request_boundary import AuthenticatedRequest
                from tia.agents.authenticated_intake_task_factory import AuthenticatedIntakeAgentTaskFactory
                from tia.agents.authenticated_intake_task_host import (
                    AuthenticatedIntakeHostError, AuthenticatedIntakeTaskHost,
                    IntakeTaskSubmission, PostgreSQLAuthenticatedIntakeSignalReader,
                )
                from tia.agents.model_routing import DataClassification
                from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
                from tia.agents.postgres_task_provenance import (
                    PostgreSQLD03TaskProvenanceComposition,
                    PostgreSQLTaskPayloadProvenancePlanStore,
                )
                from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
                from tia.intake.permission_governance import TIA_INTAKE_TASK_ENQUEUE_PERMISSION

                with tia_connection.cursor() as cursor:
                    cursor.execute(Path("db/migrations/tia/0013_create_tia_agent_tasks.sql").read_text())
                    cursor.execute(Path("db/migrations/tia/0022_create_tia_agent_task_provenance_plans.sql").read_text())
                tia_connection.commit()

                request_envelope = AuthenticatedRequest(
                    context, "corr-tia-d03-host-001",
                )

                class RequestProvider:
                    def resolve_current_request(self):
                        return request_envelope

                class RequestGuard:
                    @contextmanager
                    def bind(self, authenticated_request):
                        if authenticated_request is not request_envelope:
                            raise AssertionError("unexpected authenticated request envelope")
                        yield context

                class FoundationAuthorization:
                    def __init__(self):
                        self.checks = []

                    def check_scope_access_as(self, trusted_context, *, permission, scope):
                        self.checks.append((trusted_context, permission, scope))

                class ClassificationResolver:
                    def resolve(self, task):
                        return DataClassification.BUSINESS_CONFIDENTIAL

                host_now = datetime(2026, 11, 28, 15, 0, tzinfo=timezone.utc)
                execution_policy = AgentExecutionPolicy(
                    policy_version="tia-host-read-only-v1",
                    primary_worker_id="EMP-TIA-TEST-WORKER",
                    allowed_alternate_worker_ids=(),
                    allowed_role_ids=("tia.agent.discovery",),
                    effect_class=AgentEffectClass.READ_ONLY,
                )
                task_factory = AuthenticatedIntakeAgentTaskFactory(
                    role_id="tia.agent.discovery",
                    input_contract="DiscoveryProfile",
                    expected_output_contract="SourcedCandidateSet",
                    payload_builder=lambda _context, loaded_signal, _request_id: {
                        "product": loaded_signal.title,
                    },
                    requested_capabilities=("approved_source.search",),
                    attempt_limit=3,
                    deadline_ttl=timedelta(minutes=10),
                    execution_policy=execution_policy,
                    clock=lambda: host_now,
                    correlation_id_factory=lambda: "corr-tia-d03-agent-task-001",
                )
                task_store = PostgreSQLAgentTaskStore(
                    tia_connection, clock=lambda: host_now,
                )
                plan_store = PostgreSQLTaskPayloadProvenancePlanStore(
                    tia_connection, clock=lambda: host_now,
                )
                composition = PostgreSQLD03TaskProvenanceComposition(
                    task_store=task_store,
                    plan_store=plan_store,
                    classification_resolver=ClassificationResolver(),
                )
                intake_reader = PostgreSQLAuthenticatedIntakeSignalReader(
                    repository=intake_repository,
                    mapping_reader=mapping_repository,
                )
                foundation_authorization = FoundationAuthorization()
                host = AuthenticatedIntakeTaskHost(
                    request_provider=RequestProvider(),
                    request_guard=RequestGuard(),
                    foundation=foundation_authorization,
                    scope_reader=intake_reader,
                    scope_permission=TIA_INTAKE_TASK_ENQUEUE_PERMISSION,
                    intake_reader=intake_reader,
                    d03_reader=reader,
                    task_factory=task_factory,
                    task_composition=composition,
                    runtime=type("RuntimeBinding", (), {"task_provenance_composition": composition})(),
                    clock=lambda: host_now,
                )
                submission = IntakeTaskSubmission(
                    signal_id=signal.signal_id,
                    request_id=request_id,
                )
                # A lost Foundation object must stop enqueue before any task or
                # provenance-plan row is committed. Restoring the same immutable
                # bytes permits a safe retry with the same task identity.
                content_store.delete_scoped("business:BUS-001", verified_record.storage_key)
                with self.assertRaises(AuthenticatedIntakeHostError):
                    host.enqueue(submission)
                self.assertEqual(
                    tia_connection.execute(
                        "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                        (task_factory.build_task(context, signal, request_id).task_id,),
                    ).fetchone()[0],
                    0,
                )
                content_store.put_scoped(
                    "business:BUS-001", verified_record.storage_key, payload,
                )
                self.assertTrue(host.enqueue(submission))
                self.assertEqual(
                    foundation_authorization.checks,
                    [
                        (context, TIA_INTAKE_TASK_ENQUEUE_PERMISSION, self.scope),
                        (context, TIA_INTAKE_TASK_ENQUEUE_PERMISSION, self.scope),
                    ],
                )
                expected_task = task_factory.build_task(context, signal, request_id)
                stored_task = task_store.get(expected_task.task_id)
                self.assertIsNotNone(stored_task)
                self.assertEqual(stored_task.task.input_payload, {"product": signal.title})
                stored_plan = plan_store.plan_task_payload(expected_task)
                self.assertEqual(
                    {field.payload_path for field in stored_plan.field_plans},
                    {"/product"},
                )
                self.assertFalse(host.enqueue(submission))
                self.assertEqual(
                    tia_connection.execute(
                        "SELECT COUNT(*) FROM tia_agent_tasks WHERE task_id=%s",
                        (expected_task.task_id,),
                    ).fetchone()[0],
                    1,
                )

                from tia.requests.repository import TradeRequestNotFound
                from tia.evidence.repository import EvidenceNotFound
                from tia.agents.postgres_authenticated_d03_intake_reader import AuthenticatedD03IntakeReaderError

                with self.assertRaises(TradeRequestNotFound):
                    request_repository.get_for_business(
                        request_id, business_id="BUS-OUT-OF-SCOPE",
                    )
                with self.assertRaises(EvidenceNotFound):
                    tia_evidence_repository.get_evidence(
                        tia_evidence.evidence_id, business_id="BUS-OUT-OF-SCOPE",
                    )
                self.assertIsNone(link_repository.get_for_request(
                    request_id=request_id,
                    request_version=request.version,
                    scope=Scope("GROUP-001", company_id="CO-001", business_id="BUS-OUT-OF-SCOPE"),
                ))
                self.assertIsNone(link_repository.get_for_request(
                    request_id=request_id,
                    request_version=request.version + 1,
                    scope=self.scope,
                ))
                with self.assertRaises(AuthenticatedD03IntakeReaderError):
                    reader.load_provenance_packet(
                        context, signal, "REQ-DOES-NOT-EXIST",
                    )
            finally:
                tia_connection.rollback()
                tia_connection.execute("SET search_path TO public")
                tia_connection.execute(f'DROP SCHEMA IF EXISTS "{tia_schema}" CASCADE')
                tia_connection.commit()
                tia_connection.close()
        finally:
            try:
                content_store.close()
            except (NameError, Exception):
                pass
            try:
                evidence_directory.cleanup()
            except (NameError, Exception):
                pass
            foundation_connection.rollback()
            foundation_connection.execute("SET search_path TO public")
            foundation_connection.execute(f'DROP SCHEMA IF EXISTS "{foundation_schema}" CASCADE')
            foundation_connection.commit()
            foundation_connection.close()

    def tearDown(self):
        self.db.close()
        with psycopg.connect(_POSTGRES_DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
