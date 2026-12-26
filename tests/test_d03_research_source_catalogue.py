"""Tests for the D03 descriptive source-catalogue projection."""
from dataclasses import replace

import pytest

from group_foundation.models import Scope
from group_operating_systems.research.models import (
    ResearchSource, ResearchSourceType, ResearchTrustTier,
)
from group_operating_systems.research.source_catalogue import ResearchSourceCatalogueProfile


def _source():
    return ResearchSource(
        source_id="SRC-PL-REGISTRY",
        scope=Scope("GRP-TIA", company_id="COMP-TRADE", business_id="BUS-TIA"),
        name="Polish Official Business Registry",
        source_type=ResearchSourceType.OFFICIAL_REGISTRY,
        trust_tier=ResearchTrustTier.TIER_1,
        source_locator="https://registry.example.pl/companies",
        permitted_use="Public company research",
        terms_ref="terms://registry",
        license_ref="license://registry",
        access_policy_ref="access://registry",
        robots_policy_ref="robots://registry",
        retrieval_mode="manual",
        rate_limit_per_minute=10,
        created_by="EMP-1",
        created_at="2026-12-26T10:00:00Z",
    )


def _profile(**overrides):
    values = dict(
        source_id="SRC-PL-REGISTRY",
        source_version=1,
        scope=Scope("GRP-TIA", company_id="COMP-TRADE", business_id="BUS-TIA"),
        canonical_domain="registry.example.pl",
        jurisdictions=("pl",),
        languages=("pl", "en"),
        commodity_categories=("fresh-fruit", "apples"),
        source_categories=("business-registry", "official-export-portal"),
        source_owner="Polish public authority",
        coverage_tags=("company-identity", "exporter-registration"),
        metadata_evidence_refs=("metadata-evidence:registry-profile-v1",),
        profile_version=1,
        reviewed_by="EMP-REVIEWER",
        reviewed_at="2026-12-26T10:00:00Z",
        review_due_at="2027-01-26T10:00:00Z",
    )
    values.update(overrides)
    return ResearchSourceCatalogueProfile(**values)


def test_profile_binds_exact_d03_source_version_scope_and_domain():
    profile = _profile()
    profile.validate_source_binding(_source())


@pytest.mark.parametrize("source", [
    replace(_source(), version=2),
    replace(_source(), source_locator="https://other.example.pl/companies"),
    replace(_source(), scope=Scope("OTHER-GROUP")),
])
def test_profile_rejects_stale_or_cross_boundary_source(source):
    with pytest.raises(ValueError, match="exact current D03 source"):
        _profile().validate_source_binding(source)


def test_profile_matches_country_language_commodity_and_source_category():
    profile = _profile()
    assert profile.matches(
        jurisdiction="PL", language="pl",
        commodity_category="apples", source_category="business-registry",
    )
    assert not profile.matches(
        jurisdiction="EG", language="pl",
        commodity_category="apples", source_category="business-registry",
    )


def test_profile_is_metadata_only_and_does_not_claim_retrieval_authority():
    profile = _profile()
    assert not hasattr(profile, "authorized")
    assert not hasattr(profile, "retrieval_grant")


@pytest.mark.parametrize("kwargs", [
    {"jurisdictions": ("PL",)},
    {"languages": ("pl", "pl")},
    {"canonical_domain": "https://registry.example.pl"},
    {"review_due_at": "2026-12-26T09:00:00Z"},
    {"metadata_evidence_refs": ()},
])
def test_profile_rejects_invalid_catalogue_metadata(kwargs):
    with pytest.raises(ValueError):
        _profile(**kwargs)
