"""Read-only comparison of Foundation audit events and witness observations.

This module reports evidence relationships only. It never repairs, replays,
deletes, rewrites, or authorizes recovery actions.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable

from .repository import AuditEvent

COMPLETE = "COMPLETE"
MATCHED = "MATCHED"
MISSING = "MISSING"
DUPLICATE = "DUPLICATE"
CONFLICT = "CONFLICT"
UNWITNESSED = "UNWITNESSED"
UNKNOWN = "UNKNOWN"

_REPORTED_STATUSES = (MATCHED, MISSING, DUPLICATE, CONFLICT, UNWITNESSED, UNKNOWN)


@dataclass(frozen=True, slots=True)
class AuditWitnessObservation:
    """Minimal witness-side reference; never carries event payload or secrets."""

    source_event_id: str
    witness_record_id: str
    payload_digest: str


@dataclass(frozen=True, slots=True)
class AuditReconciliationFinding:
    status: str
    source_event_id: str
    witness_record_ids: tuple[str, ...] = ()
    detail: str = ""


@dataclass(frozen=True, slots=True)
class AuditReconciliationReport:
    source_enumeration_status: str
    witness_enumeration_status: str
    findings: tuple[AuditReconciliationFinding, ...]

    @property
    def counts(self) -> dict[str, int]:
        result = Counter(finding.status for finding in self.findings)
        return {status: result.get(status, 0) for status in _REPORTED_STATUSES}


def audit_event_payload_digest(event: AuditEvent) -> str:
    """Hash the stable, payload-minimized identity fields used for comparison."""
    canonical = {
        "event_id": event.event_id,
        "actor_id": event.actor_id,
        "action": event.action,
        "resource_type": event.resource_type,
        "resource_id": event.resource_id,
        "scope_key": event.scope_key,
        "outcome": event.outcome,
        "reason": event.reason,
        "occurred_at": event.occurred_at,
        "correlation_id": event.correlation_id,
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def reconcile_audit_witness(
    source_events: Iterable[AuditEvent],
    witness_observations: Iterable[AuditWitnessObservation],
    *,
    source_enumeration_status: str,
    witness_enumeration_status: str,
) -> AuditReconciliationReport:
    """Compare two supplied enumerations without assuming either is complete.

    MISSING means an orphan witness reference against a COMPLETE source view.
    UNWITNESSED means a source event has no witness in a COMPLETE witness view.
    When absence cannot be established because the opposite enumeration is not
    COMPLETE, the result is UNKNOWN. Positive digest/duplicate conflicts remain
    reportable from the observations actually supplied.

    Only the exact COMPLETE status establishes completeness; all other values
    fail closed for absence-based findings.
    """
    source = tuple(source_events)
    witnesses = tuple(witness_observations)
    source_counts = Counter(event.event_id for event in source)
    source_by_id = {event.event_id: event for event in source}
    witness_by_source: dict[str, list[AuditWitnessObservation]] = defaultdict(list)
    for observation in witnesses:
        witness_by_source[observation.source_event_id].append(observation)

    findings: list[AuditReconciliationFinding] = []
    for event_id, event in source_by_id.items():
        matches = witness_by_source.get(event_id, [])
        witness_ids = tuple(item.witness_record_id for item in matches)
        if source_counts[event_id] > 1:
            findings.append(AuditReconciliationFinding(
                DUPLICATE, event_id, witness_ids, "duplicate source event identity",
            ))
        elif len(matches) > 1:
            digests = {item.payload_digest for item in matches}
            findings.append(AuditReconciliationFinding(
                CONFLICT if len(digests) > 1 else DUPLICATE,
                event_id, witness_ids,
                "witness observations disagree on digest" if len(digests) > 1
                else "multiple witness records reference one source event",
            ))
        elif not matches:
            status = UNWITNESSED if witness_enumeration_status == COMPLETE else UNKNOWN
            findings.append(AuditReconciliationFinding(
                status, event_id, (), "no witness reference observed",
            ))
        elif matches[0].payload_digest != audit_event_payload_digest(event):
            findings.append(AuditReconciliationFinding(
                CONFLICT, event_id, witness_ids, "source and witness payload digests differ",
            ))
        else:
            findings.append(AuditReconciliationFinding(
                MATCHED, event_id, witness_ids, "source and witness digest match",
            ))

    for event_id, observations in witness_by_source.items():
        if event_id not in source_by_id:
            status = MISSING if source_enumeration_status == COMPLETE else UNKNOWN
            findings.append(AuditReconciliationFinding(
                status, event_id,
                tuple(item.witness_record_id for item in observations),
                "witness reference has no source event in supplied enumeration",
            ))

    return AuditReconciliationReport(
        source_enumeration_status, witness_enumeration_status, tuple(findings),
    )
