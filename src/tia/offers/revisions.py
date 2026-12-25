"""Immutable supplier-offer revision lineage; persistence remains separately gated."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from group_foundation.models import Scope

from .models import Offer


class OfferRevisionKind(str, Enum):
    INITIAL = "initial"
    SUPPLIER_REPLACEMENT = "supplier_replacement"


@dataclass(frozen=True, slots=True)
class OfferRevision:
    """An immutable, attributable snapshot of one supplier-issued quote version."""

    revision_id: str
    offer_id: str
    revision_number: int
    kind: OfferRevisionKind
    scope: Scope
    request_id: str
    counterparty_id: str
    snapshot: Offer
    recorded_by: str
    recorded_at: str
    previous_revision_id: str | None = None
    supersedes_revision_id: str | None = None

    def __post_init__(self) -> None:
        for name in (
            "revision_id",
            "offer_id",
            "request_id",
            "counterparty_id",
            "recorded_by",
            "recorded_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        try:
            recorded_at = datetime.fromisoformat(self.recorded_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("recorded_at must be an ISO-8601 timestamp") from exc
        if recorded_at.tzinfo is None or recorded_at.utcoffset() is None:
            raise ValueError("recorded_at must include a timezone")
        if (
            isinstance(self.revision_number, bool)
            or not isinstance(self.revision_number, int)
            or self.revision_number < 1
        ):
            raise ValueError("revision_number must be a positive integer")
        if not isinstance(self.kind, OfferRevisionKind):
            raise ValueError("kind must be an OfferRevisionKind")
        if (
            not isinstance(self.scope, Scope)
            or not isinstance(self.scope.group_id, str)
            or not self.scope.group_id.strip()
            or not isinstance(self.scope.business_id, str)
            or not self.scope.business_id.strip()
        ):
            raise ValueError("An exact Group and Business scope is required")
        if not isinstance(self.snapshot, Offer):
            raise ValueError("snapshot must be an Offer")
        if (
            not isinstance(self.snapshot.quality_specs, tuple)
            or not isinstance(self.snapshot.source_evidence_ids, tuple)
            or not isinstance(self.snapshot.open_questions, tuple)
        ):
            raise ValueError("Offer snapshot collections must be immutable tuples")
        if (
            self.snapshot.offer_id != self.offer_id
            or self.snapshot.request_id != self.request_id
            or self.snapshot.counterparty_id != self.counterparty_id
            or self.snapshot.scope != self.scope
        ):
            raise ValueError("Revision identity and exact scope must match its Offer snapshot")
        if self.kind is OfferRevisionKind.INITIAL:
            if self.revision_number != 1:
                raise ValueError("An initial offer revision must be revision 1")
            if self.previous_revision_id is not None or self.supersedes_revision_id is not None:
                raise ValueError("An initial offer revision cannot have a predecessor")
        else:
            for name in ("previous_revision_id", "supersedes_revision_id"):
                value = getattr(self, name)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{name} is required for a supplier replacement")
            if self.revision_number < 2:
                raise ValueError("A supplier replacement must be revision 2 or later")
            if self.previous_revision_id != self.supersedes_revision_id:
                raise ValueError(
                    "A supplier replacement must explicitly supersede its immediate predecessor"
                )
            if self.previous_revision_id == self.revision_id:
                raise ValueError("A revision cannot supersede itself")


    @property
    def offer_record_version(self) -> int:
        """Optimistic Offer record version captured in this revision snapshot."""
        return self.snapshot.version


@dataclass(frozen=True, slots=True)
class OfferRevisionChain:
    """Validated linear history for one Offer identity; revisions are never mutated."""

    revisions: tuple[OfferRevision, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.revisions, tuple) or not self.revisions:
            raise ValueError("revisions must be a non-empty tuple")
        if any(not isinstance(item, OfferRevision) for item in self.revisions):
            raise ValueError("revisions must contain OfferRevision records")

        first = self.revisions[0]
        if first.kind is not OfferRevisionKind.INITIAL:
            raise ValueError("An offer revision chain must start with an initial revision")
        if first.revision_number != 1:
            raise ValueError("An offer revision chain must start at revision 1")

        revision_ids: set[str] = set()
        for expected_number, revision in enumerate(self.revisions, start=1):
            if revision.revision_id in revision_ids:
                raise ValueError("Revision IDs must be unique within an offer chain")
            revision_ids.add(revision.revision_id)
            if revision.revision_number != expected_number:
                raise ValueError("Offer revision numbers must be contiguous and ordered")
            if (
                revision.offer_id != first.offer_id
                or revision.scope != first.scope
                or revision.request_id != first.request_id
                or revision.counterparty_id != first.counterparty_id
            ):
                raise ValueError("Every revision must preserve offer identity and exact scope")
            if expected_number > 1:
                previous = self.revisions[expected_number - 2]
                if revision.kind is not OfferRevisionKind.SUPPLIER_REPLACEMENT:
                    raise ValueError("Only supplier replacements may follow the initial revision")
                if (
                    revision.previous_revision_id != previous.revision_id
                    or revision.supersedes_revision_id != previous.revision_id
                ):
                    raise ValueError(
                        "Each supplier replacement must supersede the immediately previous revision"
                    )

    @property
    def latest_revision(self) -> OfferRevision:
        return self.revisions[-1]

    @property
    def superseded_revision_ids(self) -> tuple[str, ...]:
        return tuple(
            item.supersedes_revision_id
            for item in self.revisions
            if item.supersedes_revision_id
        )

    def is_superseded(self, revision_id: str) -> bool:
        if not isinstance(revision_id, str) or not revision_id.strip():
            raise ValueError("revision_id is required")
        return revision_id in self.superseded_revision_ids

    def append(self, revision: OfferRevision) -> OfferRevisionChain:
        if not isinstance(revision, OfferRevision):
            raise TypeError("revision must be an OfferRevision")
        return OfferRevisionChain(self.revisions + (revision,))
