"""Business-scoped recurring SLA scan event contract and schedule factory.

This module defines a safe scheduling boundary only. It does not activate a
schedule, execute a scan, declare a breach, create an incident, or notify anyone.
"""
from __future__ import annotations

from datetime import datetime
from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.schedule_store import MisfirePolicy, RecurringSchedule
from group_foundation.models import Scope

SLA_SCAN_EVENT = "operations.sla.scan.requested"
SLA_SCAN_SCHEMA_VERSION = 1


def register_sla_scan_contract(registry: EventContractRegistry) -> None:
    """Register the exact versioned payload accepted by the platform publisher."""
    if not isinstance(registry, EventContractRegistry):
        raise TypeError("EventContractRegistry is required")
    registry.register(EventContract(
        SLA_SCAN_EVENT,
        SLA_SCAN_SCHEMA_VERSION,
        {
            "group_id": JsonKind.STRING,
            "company_id": JsonKind.STRING,
            "business_id": JsonKind.STRING,
            "service_id": JsonKind.STRING,
        },
        max_payload_bytes=4096,
    ))


def build_sla_scan_schedule(
    *,
    schedule_id: str,
    scope: Scope,
    service_id: str,
    interval_seconds: int,
    first_run_at: datetime,
    correlation_id: str,
) -> RecurringSchedule:
    """Build (but never persist/enable) one exact-Business SLA scan schedule."""
    if not isinstance(scope, Scope):
        raise ValueError("Foundation scope is required")
    if not isinstance(scope.business_id, str) or not scope.business_id.strip():
        raise ValueError("SLA scans require an exact Business scope")
    if not isinstance(service_id, str) or not service_id.strip():
        raise ValueError("service_id is required")
    if not isinstance(schedule_id, str) or not schedule_id.strip():
        raise ValueError("schedule_id is required")
    if not isinstance(correlation_id, str) or not correlation_id.strip():
        raise ValueError("correlation_id is required")
    if not isinstance(interval_seconds, int) or isinstance(interval_seconds, bool) or interval_seconds < 60:
        raise ValueError("SLA scan interval must be at least 60 seconds")
    if not isinstance(first_run_at, datetime) or first_run_at.tzinfo is None or first_run_at.utcoffset() is None:
        raise ValueError("first_run_at must be timezone-aware")
    return RecurringSchedule(
        schedule_id=schedule_id,
        business_id=scope.business_id,
        event_type=SLA_SCAN_EVENT,
        payload={
            "group_id": scope.group_id,
            "company_id": scope.company_id or "",
            "business_id": scope.business_id,
            "service_id": service_id,
        },
        correlation_id=correlation_id,
        interval_seconds=interval_seconds,
        next_run_at=first_run_at,
        schema_version=SLA_SCAN_SCHEMA_VERSION,
        misfire_policy=MisfirePolicy.COALESCE,
    )
