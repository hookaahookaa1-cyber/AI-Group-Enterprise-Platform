"""Read-only adapter from D03 source provenance to WP-1 commercial review.

The adapter consumes the public structural contract of a D03 linkage result;
it does not own D03 reads, duplicate its URL matching, or persist a relation.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from .review import ProductDiscoveryCounterpartyReviewPacket


@runtime_checkable
class DiscoveryEvidenceLinkContract(Protocol):
    """Minimal public shape of a validated D03 exact-source link result."""

    request_id: str
    candidate_id: str
    project_id: str
    evidence: tuple[object, ...]
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def has_exact_source_evidence(self) -> bool: ...


@dataclass(frozen=True, slots=True)
class ProductDiscoveryProvenanceReviewPacket:
    """WP-1 commercial review plus D03 source provenance, not claim verification."""

    commercial_review: ProductDiscoveryCounterpartyReviewPacket
    source_link: DiscoveryEvidenceLinkContract | None
    gaps: tuple[str, ...]
    warnings: tuple[str, ...]

    @property
    def assembled(self) -> bool:
        """Reference completeness only; provenance never qualifies a supplier."""
        return not self.gaps

    @property
    def has_exact_source_evidence(self) -> bool:
        return bool(
            self.source_link is not None
            and self.source_link.has_exact_source_evidence
        )


class ProductDiscoveryProvenanceError(ValueError):
    """The supplied D03 provenance results do not match WP-1 review leads."""


def build_product_discovery_provenance_review_packets(
    commercial_reviews: tuple[ProductDiscoveryCounterpartyReviewPacket, ...],
    *,
    source_links: tuple[DiscoveryEvidenceLinkContract, ...],
) -> tuple[ProductDiscoveryProvenanceReviewPacket, ...]:
    """Join already-authorized WP-1 review packets to validated D03 link results.

    D03 remains responsible for authorized project reads, complete-page checks,
    exact URL equality, scope/project validation and evidence status. This
    adapter joins only exact request/candidate IDs and preserves every D03 gap
    and warning. It never interprets D03 VERIFIED as supplier/claim verification.
    """
    if not isinstance(commercial_reviews, tuple) or any(
        not isinstance(item, ProductDiscoveryCounterpartyReviewPacket)
        for item in commercial_reviews
    ):
        raise ProductDiscoveryProvenanceError(
            "commercial_reviews must be a tuple of ProductDiscoveryCounterpartyReviewPacket values"
        )
    if not isinstance(source_links, tuple) or any(
        not isinstance(item, DiscoveryEvidenceLinkContract) for item in source_links
    ):
        raise ProductDiscoveryProvenanceError(
            "source_links must satisfy the validated D03 DiscoveryEvidenceLink contract"
        )

    by_candidate: dict[tuple[str, str], DiscoveryEvidenceLinkContract] = {}
    for link in source_links:
        if not all(
            isinstance(value, str) and value.strip()
            for value in (link.request_id, link.candidate_id, link.project_id)
        ):
            raise ProductDiscoveryProvenanceError(
                "D03 link request, candidate and project references are required"
            )
        if not isinstance(link.evidence, tuple) or not isinstance(link.gaps, tuple) or not isinstance(link.warnings, tuple):
            raise ProductDiscoveryProvenanceError("D03 link collections must be immutable tuples")
        key = (link.request_id, link.candidate_id)
        if key in by_candidate:
            raise ProductDiscoveryProvenanceError("duplicate D03 request/candidate link")
        by_candidate[key] = link

    packets = []
    consumed: set[tuple[str, str]] = set()
    for review in commercial_reviews:
        lead = review.lead
        key = (lead.request_id, lead.discovery_candidate.candidate_id)
        if key in consumed:
            raise ProductDiscoveryProvenanceError("duplicate WP-1 request/candidate review")
        consumed.add(key)
        link = by_candidate.get(key)
        gaps = set(review.gaps)
        warnings = set(review.warnings)
        if link is None:
            gaps.add("d03_exact_source_provenance_link_missing")
        else:
            gaps.update(link.gaps)
            warnings.update(link.warnings)
            warnings.add("d03_source_provenance_does_not_verify_product_capability_or_supplier")
            if not link.has_exact_source_evidence:
                warnings.add("d03_link_contains_no_exact_source_evidence")
        packets.append(ProductDiscoveryProvenanceReviewPacket(
            commercial_review=review,
            source_link=link,
            gaps=tuple(sorted(gaps)),
            warnings=tuple(sorted(warnings)),
        ))

    unexpected = set(by_candidate) - consumed
    if unexpected:
        raise ProductDiscoveryProvenanceError(
            "D03 links contain request/candidate pairs absent from the WP-1 review batch"
        )
    return tuple(sorted(
        packets,
        key=lambda item: (
            item.commercial_review.lead.request_id,
            item.commercial_review.lead.discovery_candidate.candidate_id,
        ),
    ))
