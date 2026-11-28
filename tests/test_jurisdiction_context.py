from __future__ import annotations

import pytest

from group_operating_systems.jurisdiction import (
    ActivityJurisdictionContext,
    CrossBorderReviewStatus,
    DEFAULT_COUNTRY_CODE,
    JurisdictionContextError,
)


def test_group_default_is_egypt_without_cross_border_facts():
    context = ActivityJurisdictionContext.egypt_default()

    assert DEFAULT_COUNTRY_CODE == "EG"
    assert context.country_codes == ("EG",)
    assert context.cross_border is False
    assert context.is_determined is True
    context.require_determined()


@pytest.mark.parametrize("foreign_fact", ["customer", "supplier", "currency", "website", "data_source"])
def test_foreign_association_alone_does_not_replace_egypt_default(foreign_fact):
    # Foreign associations are deliberately not resolver inputs. Only an
    # explicit, evidenced cross-border activity can add another jurisdiction.
    _ = foreign_fact
    context = ActivityJurisdictionContext.egypt_default()

    assert context.country_codes == ("EG",)
    assert context.allows_jurisdiction("EG")
    assert not context.allows_jurisdiction("US")


def test_explicit_cross_border_context_preserves_egypt_and_requires_review():
    context = ActivityJurisdictionContext.cross_border_pending(
        country_codes=("EG", "SA"),
        connection_type="cross-border service delivery",
        evidence_refs=("contract:CTR-1", "scope:ACT-1"),
    )

    assert context.country_codes == ("EG", "SA")
    assert context.review_status == CrossBorderReviewStatus.PENDING_REVIEW
    assert context.is_determined is False
    assert context.allows_jurisdiction("EG")
    assert context.allows_jurisdiction("SA")
    with pytest.raises(JurisdictionContextError, match="pending"):
        context.require_determined()


def test_determined_exception_is_activity_specific_and_requires_owner_evidence():
    context = ActivityJurisdictionContext.cross_border_determined(
        country_codes=("EG", "AE"),
        connection_type="goods movement",
        evidence_refs=("contract:CTR-2",),
        reviewed_by="qualified-reviewer-1",
        determination_ref="determination:DET-2",
        owner_approval_ref="approval:APR-2",
    )

    assert context.is_determined is True
    context.require_determined()
    assert context.country_codes == ("EG", "AE")
    assert ActivityJurisdictionContext.egypt_default().country_codes == ("EG",)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"country_codes": ("SA",), "connection_type": "service", "evidence_refs": ("e1",)},
        {"country_codes": ("EG",), "connection_type": "service", "evidence_refs": ("e1",)},
        {"country_codes": ("EG", "SA"), "connection_type": "", "evidence_refs": ("e1",)},
        {"country_codes": ("EG", "SA"), "connection_type": "service", "evidence_refs": ()},
        {"country_codes": ("EG", "SA"), "connection_type": "service", "evidence_refs": ("e1", "e1")},
    ],
)
def test_invalid_cross_border_context_is_rejected(kwargs):
    with pytest.raises(JurisdictionContextError):
        ActivityJurisdictionContext.cross_border_pending(**kwargs)


def test_non_cross_border_context_cannot_smuggle_foreign_country():
    with pytest.raises(JurisdictionContextError, match="sole default country"):
        ActivityJurisdictionContext(country_codes=("EG", "US"))


def test_determined_context_requires_reviewer_determination_and_owner_approval():
    with pytest.raises(JurisdictionContextError, match="reviewer"):
        ActivityJurisdictionContext(
            cross_border=True,
            country_codes=("EG", "US"),
            connection_type="contracting party",
            evidence_refs=("contract:CTR-3",),
            review_status=CrossBorderReviewStatus.DETERMINED,
            reviewed_by="reviewer-1",
            determination_ref="DET-3",
        )


def test_country_codes_must_be_unique_uppercase_iso_alpha2():
    with pytest.raises(JurisdictionContextError):
        ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "eg"),
            connection_type="service",
            evidence_refs=("e1",),
        )
    with pytest.raises(JurisdictionContextError):
        ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "EG"),
            connection_type="service",
            evidence_refs=("e1",),
        )


def test_currency_and_governing_law_are_not_inferred_from_country_context():
    context = ActivityJurisdictionContext.egypt_default()

    assert not hasattr(context, "currency")
    assert not hasattr(context, "governing_law")
    assert not hasattr(context, "tax_rate")
