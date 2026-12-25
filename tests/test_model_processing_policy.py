from dataclasses import replace

import pytest

from group_foundation.models import Scope
from group_operating_systems.research.model_processing_policy import (
    MODEL_PROCESSING_PURPOSE,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
    ModelProcessingSourceAuthorization,
    ProviderTransferDisposition,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification,
    SourcePolicyVerificationReceipt,
)


@pytest.fixture
def source_scope():
    return Scope(group_id="group-1", company_id="company-1", business_id="business-1")


@pytest.fixture
def policy_receipt(source_scope):
    return SourcePolicyVerificationReceipt(
        verification_ref="policy-verification-1",
        verifier_id="trusted-policy-verifier",
        source_id="source-1",
        source_version=3,
        scope=source_scope,
        source_locator="https://example.test/catalog",
        permitted_use="research",
        retrieval_mode="manual",
        purpose=MODEL_PROCESSING_PURPOSE,
        terms_ref="terms-1",
        license_ref="license-1",
        access_policy_ref="access-1",
        robots_policy_ref="robots-1",
        terms_verification=PolicyVerification.VERIFIED,
        license_verification=PolicyVerification.VERIFIED,
        access_verification=PolicyVerification.VERIFIED,
        robots_verification=PolicyVerification.VERIFIED,
        terms_evidence_ref="terms-evidence-1",
        license_evidence_ref="license-evidence-1",
        access_evidence_ref="access-evidence-1",
        robots_evidence_ref="robots-evidence-1",
        verified_at="2026-12-23T10:00:00Z",
        expires_at="2026-12-23T18:00:00Z",
    )


@pytest.fixture
def authorization(source_scope):
    return ModelProcessingSourceAuthorization(
        authorization_ref="model-transfer-1",
        authorizer_id="trusted-transfer-authorizer",
        source_id="source-1",
        source_version=3,
        scope=source_scope,
        project_id="project-1",
        project_version=5,
        evidence_ids=("evidence-1",),
        evidence_versions=(7,),
        evidence_content_hashes=("a" * 64,),
        purpose=MODEL_PROCESSING_PURPOSE,
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        disposition=ProviderTransferDisposition.ALLOW,
        policy_verification_ref="policy-verification-1",
        verified_evidence_refs=(
            "terms-evidence-1", "license-evidence-1",
            "access-evidence-1", "robots-evidence-1", "source-evidence-1",
        ),
        issued_at="2026-12-23T10:05:00Z",
        expires_at="2026-12-23T10:15:00Z",
    )


def test_exact_live_model_processing_transfer_is_permitted(
    authorization, policy_receipt, source_scope,
):
    assert authorization.permits(
        source_id="source-1",
        source_version=3,
        scope=source_scope,
        project_id="project-1",
        project_version=5,
        evidence_ids=("evidence-1",),
        evidence_versions=(7,),
        evidence_content_hashes=("a" * 64,),
        purpose=MODEL_PROCESSING_PURPOSE,
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        policy_receipt=policy_receipt,
        now="2026-12-23T10:10:00Z",
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"source_id": "source-other"},
        {"source_version": 4},
        {"project_id": "project-other"},
        {"project_version": 6},
        {"evidence_ids": ("evidence-other",)},
        {"evidence_versions": (8,)},
        {"evidence_content_hashes": ("b" * 64,)},
        {"purpose": "research"},
        {"destination_class": "unknown_external_model"},
        {"now": "2026-12-23T10:15:00Z"},
    ],
)
def test_transfer_authorization_rejects_identity_or_time_mismatch(
    authorization, policy_receipt, source_scope, overrides,
):
    args = {
        "source_id": "source-1",
        "source_version": 3,
        "scope": source_scope,
        "project_id": "project-1",
        "project_version": 5,
        "evidence_ids": ("evidence-1",),
        "evidence_versions": (7,),
        "evidence_content_hashes": ("a" * 64,),
        "purpose": MODEL_PROCESSING_PURPOSE,
        "destination_class": UNPAID_EXTERNAL_MODEL_DESTINATION,
        "policy_receipt": policy_receipt,
        "now": "2026-12-23T10:10:00Z",
    }
    args.update(overrides)
    assert not authorization.permits(**args)


def test_authorization_rejects_misaligned_evidence_versions_and_hashes(
    authorization, policy_receipt, source_scope,
):
    with pytest.raises(ValueError, match="versions must align"):
        replace(authorization, evidence_versions=(7, 8))
    with pytest.raises(ValueError, match="content hashes must align"):
        replace(authorization, evidence_content_hashes=("a" * 64, "b" * 64))
    with pytest.raises(ValueError, match="unique evidence IDs"):
        replace(authorization, evidence_ids=("evidence-1", "evidence-1"))


def test_authorization_covers_only_exact_project_evidence_version_and_digest(
    authorization,
):
    assert authorization.covers_evidence_object(
        evidence_id="evidence-1",
        evidence_version=7,
        project_id="project-1",
        project_version=5,
        content_hash="a" * 64,
    )
    assert not authorization.covers_evidence_object(
        evidence_id="evidence-other",
        evidence_version=7,
        project_id="project-1",
        project_version=5,
        content_hash="a" * 64,
    )
    assert not authorization.covers_evidence_object(
        evidence_id="evidence-1",
        evidence_version=8,
        project_id="project-1",
        project_version=5,
        content_hash="a" * 64,
    )
    assert not authorization.covers_evidence_object(
        evidence_id="evidence-1",
        evidence_version=7,
        project_id="project-other",
        project_version=5,
        content_hash="a" * 64,
    )
    assert not authorization.covers_evidence_object(
        evidence_id="evidence-1",
        evidence_version=7,
        project_id="project-1",
        project_version=5,
        content_hash="b" * 64,
    )


def test_deny_is_never_overridden_by_verified_source_policy(
    authorization, policy_receipt, source_scope,
):
    denied = replace(authorization, disposition=ProviderTransferDisposition.DENY)
    assert not denied.permits(
        source_id="source-1",
        source_version=3,
        scope=source_scope,
        project_id="project-1",
        project_version=5,
        evidence_ids=("evidence-1",),
        evidence_versions=(7,),
        evidence_content_hashes=("a" * 64,),
        purpose=MODEL_PROCESSING_PURPOSE,
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        policy_receipt=policy_receipt,
        now="2026-12-23T10:10:00Z",
    )


def test_policy_receipt_must_be_for_model_processing(
    authorization, policy_receipt, source_scope,
):
    other_purpose = replace(policy_receipt, purpose="research")
    assert not authorization.permits(
        source_id="source-1",
        source_version=3,
        scope=source_scope,
        project_id="project-1",
        project_version=5,
        evidence_ids=("evidence-1",),
        evidence_versions=(7,),
        evidence_content_hashes=("a" * 64,),
        purpose=MODEL_PROCESSING_PURPOSE,
        destination_class=UNPAID_EXTERNAL_MODEL_DESTINATION,
        policy_receipt=other_purpose,
        now="2026-12-23T10:10:00Z",
    )
