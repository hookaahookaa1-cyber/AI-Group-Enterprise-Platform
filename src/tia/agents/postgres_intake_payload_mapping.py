"""Caller-managed PostgreSQL storage for immutable Intake payload provenance mappings."""
from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedRequestContext
from ai_group_platform.schema_migrations import SchemaMigration

from .model_routing import DataClassification
from ..research_integration.contracts import D03SourcePolicyVerificationReceipt
from .task_payload_intake_planner import (
    IntakePayloadMappingSetMetadata,
    IntakeTaskPayloadFieldMapping,
    VerifiedIntakePayloadMappingSet,
    intake_payload_mapping_set_digest,
    source_policy_receipts_digest,
)


class IntakePayloadMappingError(RuntimeError):
    """Persisted Intake payload mappings are missing, conflicting or malformed."""


class IntakePayloadMappingNotReady(IntakePayloadMappingError):
    """The latest immutable mapping set is not safe for task-host consumption."""


@dataclass(frozen=True, slots=True)
class IntakePayloadMappingSetWriteOutcome:
    mapping_set_id: str
    mapping_set_version: int
    mapping_set_digest: str
    payload_sha256: str
    audit_delivery_state: str
    idempotent_replay: bool
    predecessor_mapping_set_id: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.mapping_set_id, str) or not self.mapping_set_id.strip():
            raise ValueError("mapping_set_id is required")
        if isinstance(self.mapping_set_version, bool) or not isinstance(self.mapping_set_version, int) or self.mapping_set_version < 1:
            raise ValueError("mapping_set_version must be positive")
        for name in ("mapping_set_digest", "payload_sha256"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if self.audit_delivery_state not in {"PENDING", "DELIVERED", "UNKNOWN", "QUARANTINED"}:
            raise ValueError("unsupported audit delivery state")
        if not isinstance(self.idempotent_replay, bool):
            raise ValueError("idempotent_replay must be boolean")


class PostgreSQLIntakePayloadMappingRepository:
    """Persists exact field mappings; D03 masters remain outside TIA storage.

    The caller owns the connection and transaction. Reads are filtered through
    the parent signal's persisted Business scope. Mapping rows are immutable.
    """

    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _validate(signal_id: str, request_id: str, business_id: str,
                  mappings: tuple[IntakeTaskPayloadFieldMapping, ...]) -> None:
        for name, value in (("signal_id", signal_id), ("request_id", request_id),
                            ("business_id", business_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(mappings, tuple) or not mappings:
            raise ValueError("a non-empty immutable mapping tuple is required")
        if any(not isinstance(item, IntakeTaskPayloadFieldMapping) for item in mappings):
            raise TypeError("all mappings must be IntakeTaskPayloadFieldMapping values")
        paths = tuple(item.payload_path for item in mappings)
        if len(set(paths)) != len(paths):
            raise ValueError("payload paths must be unique within a request")

    @staticmethod
    def _canonical_json(value: object) -> str:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def _decode_json(value: object) -> object:
        return json.loads(value) if isinstance(value, str) else value

    @staticmethod
    def _parse_datetime(value: object) -> datetime:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise IntakePayloadMappingError("persisted timestamps must be timezone-aware")
        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _mapping_set_id(
        *, signal_id: str, request_id: str, scope: Scope, created_by: str,
        principal_id: str, idempotency_key_digest: str,
    ) -> str:
        identity = {
            "source_system": "tia.intake.payload_mapping",
            "signal_id": signal_id,
            "request_id": request_id,
            "scope": {
                "group_id": scope.group_id,
                "company_id": scope.company_id,
                "business_id": scope.business_id,
            },
            "created_by": created_by,
            "principal_id": principal_id,
            "idempotency_key_digest": idempotency_key_digest,
        }
        canonical = PostgreSQLIntakePayloadMappingRepository._canonical_json(identity)
        return "IMSET-" + PostgreSQLIntakePayloadMappingRepository._digest(canonical)

    @staticmethod
    def _metadata_from_row(
        row: dict[str, object], *, audit_delivery_state: str,
    ) -> IntakePayloadMappingSetMetadata:
        return IntakePayloadMappingSetMetadata(
            mapping_set_id=row["mapping_set_id"],
            mapping_set_version=row["mapping_set_version"],
            signal_id=row["signal_id"],
            request_id=row["request_id"],
            scope=Scope(
                group_id=row["group_id"],
                company_id=row.get("company_id"),
                business_id=row["business_id"],
            ),
            parent_signal_version=row["parent_signal_version"],
            parent_request_version=row["parent_request_version"],
            payload_sha256=row["payload_sha256"],
            mapping_set_digest=row["mapping_set_digest"],
            classification_policy_id=row["classification_policy_id"],
            classification_policy_version=row["classification_policy_version"],
            source_policy_receipt_refs=tuple(sorted(
                item.verification_ref
                for item in PostgreSQLIntakePayloadMappingRepository._decode_receipts(
                    row["source_policy_receipts_json"]
                )
            )),
            source_policy_receipts_digest=row["source_policy_receipts_digest"],
            audit_delivery_state=audit_delivery_state,
            created_by=row["created_by"],
            principal_id=row["principal_id"],
            created_at=PostgreSQLIntakePayloadMappingRepository._parse_datetime(row["created_at"]),
            idempotency_key_digest=row["idempotency_key_digest"],
            predecessor_mapping_set_id=row.get("predecessor_mapping_set_id"),
        )

    @staticmethod
    def _decode_receipts(raw: object) -> tuple[D03SourcePolicyVerificationReceipt, ...]:
        decoded = PostgreSQLIntakePayloadMappingRepository._decode_json(raw)
        if not isinstance(decoded, list) or not decoded:
            raise IntakePayloadMappingError("persisted D03 source-policy receipts are missing or malformed")
        try:
            receipts = tuple(D03SourcePolicyVerificationReceipt.from_dict(item) for item in decoded)
        except (KeyError, TypeError, ValueError) as exc:
            raise IntakePayloadMappingError("persisted D03 source-policy receipt is malformed") from exc
        if len({item.verification_ref for item in receipts}) != len(receipts):
            raise IntakePayloadMappingError("persisted D03 source-policy receipt references are duplicated")
        return tuple(sorted(receipts, key=lambda item: item.verification_ref))

    @staticmethod
    def _decode_fields(rows) -> tuple[IntakeTaskPayloadFieldMapping, ...]:
        def decode_ids(raw: object) -> tuple[str, ...]:
            decoded = PostgreSQLIntakePayloadMappingRepository._decode_json(raw)
            if (
                not isinstance(decoded, list) or not decoded
                or any(not isinstance(item, str) or not item.strip() for item in decoded)
                or len(set(decoded)) != len(decoded)
            ):
                raise IntakePayloadMappingError("persisted evidence references must be non-empty unique JSON arrays")
            return tuple(decoded)

        try:
            fields = tuple(
                IntakeTaskPayloadFieldMapping(
                    payload_path=row[0],
                    hypothesis_id=row[1],
                    tia_evidence_ids=decode_ids(row[2]),
                    d03_evidence_ids=decode_ids(row[3]),
                    classification=DataClassification(row[4]),
                )
                for row in rows
            )
        except (TypeError, ValueError, KeyError) as exc:
            raise IntakePayloadMappingError("persisted Intake mapping-set field is malformed") from exc
        if not fields or len({item.payload_path for item in fields}) != len(fields):
            raise IntakePayloadMappingError("persisted Intake mapping-set fields are empty or duplicated")
        if any(item.classification is not DataClassification.BUSINESS_CONFIDENTIAL for item in fields):
            raise IntakePayloadMappingError("WP-3 Intake mapping-set fields must remain BUSINESS_CONFIDENTIAL")
        return tuple(sorted(fields, key=lambda item: item.payload_path))

    def create_revision(
        self,
        *,
        signal_id: str,
        request_id: str,
        scope: Scope,
        parent_signal_version: int,
        parent_request_version: int,
        payload_sha256: str,
        field_mappings: tuple[IntakeTaskPayloadFieldMapping, ...],
        source_policy_receipts: tuple[D03SourcePolicyVerificationReceipt, ...],
        classification_policy_id: str,
        classification_policy_version: str,
        created_by: str,
        principal_id: str,
        actor_kind: str,
        idempotency_key_digest: str,
        created_at: datetime,
    ) -> IntakePayloadMappingSetWriteOutcome:
        """Insert one immutable mapping revision and its audit intent in the caller's TIA transaction."""
        if not isinstance(scope, Scope):
            raise TypeError("exact Foundation scope is required")
        for name, value in (
            ("signal_id", signal_id), ("request_id", request_id),
            ("created_by", created_by), ("principal_id", principal_id),
            ("classification_policy_id", classification_policy_id),
            ("classification_policy_version", classification_policy_version),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        for name, value in (
            ("parent_signal_version", parent_signal_version),
            ("parent_request_version", parent_request_version),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name, value in (("payload_sha256", payload_sha256), ("idempotency_key_digest", idempotency_key_digest)):
            if not isinstance(value, str) or len(value) != 64 or any(char not in "0123456789abcdef" for char in value):
                raise ValueError(f"{name} must be a lowercase SHA-256 digest")
        if not isinstance(created_at, datetime) or created_at.tzinfo is None or created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware")
        created_at = created_at.astimezone(timezone.utc)
        if actor_kind not in {"employee", "virtual_agent_employee"}:
            raise ValueError("actor_kind must come from the authenticated Foundation principal")
        if classification_policy_id != "DEC-TIA-WP2-WP3-CLASSIFICATION-001" or classification_policy_version != "1":
            raise IntakePayloadMappingError("unapproved Intake classification policy reference")
        if not isinstance(field_mappings, tuple) or not field_mappings or any(
            not isinstance(item, IntakeTaskPayloadFieldMapping) for item in field_mappings
        ):
            raise TypeError("typed Intake field mappings are required")
        if len({item.payload_path for item in field_mappings}) != len(field_mappings):
            raise IntakePayloadMappingError("payload paths must be unique within one mapping-set revision")
        if any(item.classification is not DataClassification.BUSINESS_CONFIDENTIAL for item in field_mappings):
            raise IntakePayloadMappingError("caller-supplied classification downgrades are not accepted")
        if not isinstance(source_policy_receipts, tuple) or not source_policy_receipts or any(
            not isinstance(item, D03SourcePolicyVerificationReceipt) for item in source_policy_receipts
        ):
            raise TypeError("trusted D03 source-policy receipts are required")
        if len({item.verification_ref for item in source_policy_receipts}) != len(source_policy_receipts):
            raise IntakePayloadMappingError("D03 source-policy receipt references must be unique")
        for receipt in source_policy_receipts:
            if (
                receipt.scope != scope
                or receipt.purpose != "tia.intake.payload_mapping.write"
                or any(status != "verified" for status in (
                    receipt.terms_verification, receipt.license_verification,
                    receipt.access_verification, receipt.robots_verification,
                ))
                or receipt._parse_time(receipt.expires_at) <= created_at
            ):
                raise IntakePayloadMappingError("D03 source-policy receipt is not valid for exact internal Intake mapping use")
        field_mappings = tuple(sorted(field_mappings, key=lambda item: item.payload_path))
        source_policy_receipts = tuple(sorted(source_policy_receipts, key=lambda item: item.verification_ref))
        receipt_digest = source_policy_receipts_digest(source_policy_receipts)
        mapping_set_id = self._mapping_set_id(
            signal_id=signal_id, request_id=request_id, scope=scope,
            created_by=created_by, principal_id=principal_id,
            idempotency_key_digest=idempotency_key_digest,
        )
        identity_lock = self._digest(self._canonical_json({
            "business_id": scope.business_id,
            "created_by": created_by,
            "idempotency_key_digest": idempotency_key_digest,
        }))
        with self._connection.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (identity_lock,))
            cur.execute(
                """SELECT to_jsonb(ms), ob.delivery_state
                     FROM tia_intake_payload_mapping_sets AS ms
                     JOIN tia_intake_payload_mapping_audit_outbox AS ob
                       ON ob.mapping_set_id = ms.mapping_set_id
                    WHERE ms.business_id=%s AND ms.created_by=%s AND ms.idempotency_key_digest=%s""",
                (scope.business_id, created_by, idempotency_key_digest),
            )
            existing = cur.fetchone()
            if existing is not None:
                existing_row = self._decode_json(existing[0])
                existing_state = existing[1]
                existing_metadata = self._metadata_from_row(existing_row, audit_delivery_state=existing_state)
                expected_metadata = IntakePayloadMappingSetMetadata(
                    mapping_set_id=existing_metadata.mapping_set_id,
                    mapping_set_version=existing_metadata.mapping_set_version,
                    signal_id=signal_id,
                    request_id=request_id,
                    scope=scope,
                    parent_signal_version=parent_signal_version,
                    parent_request_version=parent_request_version,
                    payload_sha256=payload_sha256,
                    mapping_set_digest="0" * 64,
                    classification_policy_id=classification_policy_id,
                    classification_policy_version=classification_policy_version,
                    source_policy_receipt_refs=tuple(item.verification_ref for item in source_policy_receipts),
                    source_policy_receipts_digest=receipt_digest,
                    audit_delivery_state=existing_state,
                    created_by=created_by,
                    principal_id=principal_id,
                    created_at=existing_metadata.created_at,
                    idempotency_key_digest=idempotency_key_digest,
                    predecessor_mapping_set_id=existing_metadata.predecessor_mapping_set_id,
                )
                expected_digest = intake_payload_mapping_set_digest(
                    metadata=expected_metadata,
                    field_mappings=field_mappings,
                    source_policy_receipts=source_policy_receipts,
                )
                if (
                    existing_metadata.mapping_set_id != mapping_set_id
                    or existing_metadata.mapping_set_digest != expected_digest
                    or existing_metadata.payload_sha256 != payload_sha256
                    or existing_metadata.principal_id != principal_id
                ):
                    raise IntakePayloadMappingError("idempotency key was reused for different immutable mapping content")
                return IntakePayloadMappingSetWriteOutcome(
                    mapping_set_id=existing_metadata.mapping_set_id,
                    mapping_set_version=existing_metadata.mapping_set_version,
                    mapping_set_digest=existing_metadata.mapping_set_digest,
                    payload_sha256=existing_metadata.payload_sha256,
                    audit_delivery_state=existing_state,
                    idempotent_replay=True,
                    predecessor_mapping_set_id=existing_metadata.predecessor_mapping_set_id,
                )

            cur.execute(
                """SELECT group_id, company_id, business_id, version
                     FROM tia_intake_signals WHERE signal_id=%s FOR UPDATE""",
                (signal_id,),
            )
            signal_row = cur.fetchone()
            cur.execute(
                """SELECT group_id, company_id, business_id, version
                     FROM tia_trade_requests WHERE request_id=%s FOR UPDATE""",
                (request_id,),
            )
            request_row = cur.fetchone()
            expected_scope = (scope.group_id, scope.company_id, scope.business_id)
            if (
                signal_row is None or request_row is None
                or tuple(signal_row[:3]) != expected_scope
                or tuple(request_row[:3]) != expected_scope
                or signal_row[3] != parent_signal_version
                or request_row[3] != parent_request_version
            ):
                raise IntakePayloadMappingError("mapping write parent scope or version changed before commit")

            cur.execute(
                """SELECT mapping_set_id, mapping_set_version
                     FROM tia_intake_payload_mapping_sets
                    WHERE signal_id=%s AND request_id=%s
                    ORDER BY mapping_set_version DESC LIMIT 1""",
                (signal_id, request_id),
            )
            latest = cur.fetchone()
            mapping_set_version = 1 if latest is None else latest[1] + 1
            predecessor = None if latest is None else latest[0]
            metadata = IntakePayloadMappingSetMetadata(
                mapping_set_id=mapping_set_id,
                mapping_set_version=mapping_set_version,
                signal_id=signal_id,
                request_id=request_id,
                scope=scope,
                parent_signal_version=parent_signal_version,
                parent_request_version=parent_request_version,
                payload_sha256=payload_sha256,
                mapping_set_digest="0" * 64,
                classification_policy_id=classification_policy_id,
                classification_policy_version=classification_policy_version,
                source_policy_receipt_refs=tuple(item.verification_ref for item in source_policy_receipts),
                source_policy_receipts_digest=receipt_digest,
                audit_delivery_state="PENDING",
                created_by=created_by,
                principal_id=principal_id,
                created_at=created_at,
                idempotency_key_digest=idempotency_key_digest,
                predecessor_mapping_set_id=predecessor,
            )
            mapping_digest = intake_payload_mapping_set_digest(
                metadata=metadata,
                field_mappings=field_mappings,
                source_policy_receipts=source_policy_receipts,
            )
            metadata = replace(metadata, mapping_set_digest=mapping_digest)
            receipts_json = self._canonical_json([item.to_dict() for item in source_policy_receipts])
            evidence_refs = sorted({
                *(f"tia:{value}" for item in field_mappings for value in item.tia_evidence_ids),
                *(f"d03:{value}" for item in field_mappings for value in item.d03_evidence_ids),
            })
            evidence_digest = self._digest(self._canonical_json(evidence_refs))
            event_projection = {
                "schema": "tia.intake.payload_mapping.audit.v1",
                "action": "tia.intake.payload_mapping.create",
                "resource_type": "tia_intake_payload_mapping_set",
                "resource_id": mapping_set_id,
                "actor_kind": actor_kind,
                "actor_employee_id": created_by,
                "actor_principal_id": principal_id,
                "scope": {
                    "group_id": scope.group_id,
                    "company_id": scope.company_id,
                    "business_id": scope.business_id,
                },
                "signal_id": signal_id,
                "request_id": request_id,
                "parent_signal_version": parent_signal_version,
                "parent_request_version": parent_request_version,
                "mapping_set_id": mapping_set_id,
                "mapping_set_version": mapping_set_version,
                "predecessor_mapping_set_id": predecessor,
                "payload_sha256": payload_sha256,
                "mapping_set_digest": mapping_digest,
                "field_count": len(field_mappings),
                "evidence_reference_count": len(evidence_refs),
                "evidence_reference_digest": evidence_digest,
                "source_policy_receipt_refs": [item.verification_ref for item in source_policy_receipts],
                "source_policy_receipts_digest": receipt_digest,
                "classification": DataClassification.BUSINESS_CONFIDENTIAL.value,
                "classification_policy_id": classification_policy_id,
                "classification_policy_version": classification_policy_version,
                "idempotency_key_digest": idempotency_key_digest,
                "occurred_at": created_at.isoformat(),
                "outcome": "CREATED",
            }
            event_json = self._canonical_json(event_projection)
            event_digest = self._digest(event_json)
            cur.execute(
                """INSERT INTO tia_intake_payload_mapping_sets (
                    mapping_set_id, signal_id, request_id, group_id, company_id, business_id,
                    mapping_set_version, predecessor_mapping_set_id, parent_signal_version,
                    parent_request_version, payload_sha256, mapping_set_digest,
                    classification_policy_id, classification_policy_version,
                    source_policy_receipts_json, source_policy_receipts_digest,
                    created_by, principal_id, created_at, idempotency_key_digest, field_count
                ) VALUES (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s
                )""",
                (
                    mapping_set_id, signal_id, request_id, scope.group_id, scope.company_id,
                    scope.business_id, mapping_set_version, predecessor, parent_signal_version,
                    parent_request_version, payload_sha256, mapping_digest, classification_policy_id,
                    classification_policy_version, receipts_json, receipt_digest, created_by,
                    principal_id, created_at, idempotency_key_digest, len(field_mappings),
                ),
            )
            for item in field_mappings:
                cur.execute(
                    """INSERT INTO tia_intake_payload_mapping_set_fields (
                        mapping_set_id, payload_path, hypothesis_id, tia_evidence_ids_json,
                        d03_evidence_ids_json, classification
                    ) VALUES (%s,%s,%s,%s::jsonb,%s::jsonb,%s)""",
                    (
                        mapping_set_id, item.payload_path, item.hypothesis_id,
                        self._canonical_json(list(item.tia_evidence_ids)),
                        self._canonical_json(list(item.d03_evidence_ids)),
                        item.classification.value,
                    ),
                )
            cur.execute(
                """INSERT INTO tia_intake_payload_mapping_audit_outbox (
                    outbox_id, mapping_set_id, source_system, source_event_id, event_json,
                    event_digest, delivery_state, created_at
                ) VALUES (%s,%s,%s,%s,%s::jsonb,%s,'PENDING',%s)""",
                (
                    mapping_set_id, mapping_set_id, "tia.intake.payload_mapping",
                    mapping_set_id, event_json, event_digest, created_at,
                ),
            )
        return IntakePayloadMappingSetWriteOutcome(
            mapping_set_id=mapping_set_id,
            mapping_set_version=mapping_set_version,
            mapping_set_digest=mapping_digest,
            payload_sha256=payload_sha256,
            audit_delivery_state="PENDING",
            idempotent_replay=False,
            predecessor_mapping_set_id=predecessor,
        )

    def save_for_request(self, **kwargs):
        raise IntakePayloadMappingError(
            "unauthenticated legacy mapping writes are disabled; use TIAApplication.create_intake_payload_mapping_set_as"
        )

    def load_verified_payload_mapping_set(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> VerifiedIntakePayloadMappingSet:
        """Load only the latest DELIVERED revision, bound to current parent versions."""
        if not isinstance(context, TrustedRequestContext):
            raise TypeError("Foundation TrustedRequestContext is required")
        for name, value in (("signal_id", signal_id), ("request_id", request_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        with self._connection.cursor() as cur:
            cur.execute(
                """SELECT to_jsonb(ms), to_jsonb(ob),
                          s.group_id, s.company_id, s.business_id, s.version,
                          r.group_id, r.company_id, r.business_id, r.version
                     FROM tia_intake_payload_mapping_sets AS ms
                     JOIN tia_intake_payload_mapping_audit_outbox AS ob
                       ON ob.mapping_set_id = ms.mapping_set_id
                     JOIN tia_intake_signals AS s
                       ON s.signal_id = ms.signal_id AND s.business_id = ms.business_id
                     JOIN tia_trade_requests AS r
                       ON r.request_id = ms.request_id AND r.business_id = ms.business_id
                    WHERE ms.signal_id=%s AND ms.request_id=%s
                    ORDER BY ms.mapping_set_version DESC LIMIT 1""",
                (signal_id, request_id),
            )
            row = cur.fetchone()
            if row is None:
                raise IntakePayloadMappingNotReady("no immutable Intake mapping-set revision exists for this request")
            mapping_row = self._decode_json(row[0])
            outbox_row = self._decode_json(row[1])
            current_signal_scope = tuple(row[2:5])
            current_request_scope = tuple(row[6:9])
            current_signal_version = row[5]
            current_request_version = row[9]
            cur.execute(
                """SELECT payload_path, hypothesis_id, tia_evidence_ids_json,
                          d03_evidence_ids_json, classification
                     FROM tia_intake_payload_mapping_set_fields
                    WHERE mapping_set_id=%s ORDER BY payload_path""",
                (mapping_row["mapping_set_id"],),
            )
            field_rows = cur.fetchall()

        state = outbox_row["delivery_state"]
        if state != "DELIVERED":
            raise IntakePayloadMappingNotReady(
                f"latest Intake mapping-set revision is {state}; task-host consumption requires DELIVERED"
            )
        if (
            tuple(current_signal_scope) != (
                mapping_row["group_id"], mapping_row.get("company_id"), mapping_row["business_id"],
            )
            or tuple(current_request_scope) != (
                mapping_row["group_id"], mapping_row.get("company_id"), mapping_row["business_id"],
            )
            or current_signal_version != mapping_row["parent_signal_version"]
            or current_request_version != mapping_row["parent_request_version"]
        ):
            raise IntakePayloadMappingNotReady("latest Intake mapping set is stale against its signal or request parent")
        if (
            outbox_row["outbox_id"] != mapping_row["mapping_set_id"]
            or outbox_row["mapping_set_id"] != mapping_row["mapping_set_id"]
            or outbox_row["source_system"] != "tia.intake.payload_mapping"
            or outbox_row["source_event_id"] != mapping_row["mapping_set_id"]
            or outbox_row["foundation_event_id"] != outbox_row["source_event_id"]
            or outbox_row["delivered_at"] is None
        ):
            raise IntakePayloadMappingError("delivered Foundation audit identity does not match the immutable mapping set")

        event_projection = self._decode_json(outbox_row["event_json"])
        event_json = self._canonical_json(event_projection)
        if self._digest(event_json) != outbox_row["event_digest"]:
            raise IntakePayloadMappingError("immutable Intake audit projection digest is invalid")
        if (
            event_projection.get("schema") != "tia.intake.payload_mapping.audit.v1"
            or event_projection.get("action") != "tia.intake.payload_mapping.create"
            or event_projection.get("resource_type") != "tia_intake_payload_mapping_set"
            or event_projection.get("resource_id") != mapping_row["mapping_set_id"]
            or event_projection.get("mapping_set_digest") != mapping_row["mapping_set_digest"]
            or event_projection.get("signal_id") != mapping_row["signal_id"]
            or event_projection.get("request_id") != mapping_row["request_id"]
            or event_projection.get("parent_signal_version") != mapping_row["parent_signal_version"]
            or event_projection.get("parent_request_version") != mapping_row["parent_request_version"]
            or event_projection.get("scope") != {
                "group_id": mapping_row["group_id"],
                "company_id": mapping_row.get("company_id"),
                "business_id": mapping_row["business_id"],
            }
            or event_projection.get("classification") != DataClassification.BUSINESS_CONFIDENTIAL.value
            or event_projection.get("classification_policy_id") != mapping_row["classification_policy_id"]
            or event_projection.get("classification_policy_version") != mapping_row["classification_policy_version"]
            or event_projection.get("actor_employee_id") != mapping_row["created_by"]
            or event_projection.get("source_policy_receipts_digest") != mapping_row["source_policy_receipts_digest"]
        ):
            raise IntakePayloadMappingError("Foundation audit projection does not bind the exact mapping-set revision")

        receipts = self._decode_receipts(mapping_row["source_policy_receipts_json"])
        fields = self._decode_fields(field_rows)
        if len(fields) != mapping_row["field_count"]:
            raise IntakePayloadMappingError("persisted mapping-set field count does not match its immutable parent")
        metadata = self._metadata_from_row(mapping_row, audit_delivery_state=state)
        return VerifiedIntakePayloadMappingSet(
            metadata=metadata,
            field_mappings=fields,
            source_policy_receipts=receipts,
        )

    def load_payload_field_mappings(
        self, context: TrustedRequestContext, signal_id: str, request_id: str,
    ) -> tuple[IntakeTaskPayloadFieldMapping, ...]:
        """Compatibility projection; only the latest verified DELIVERED revision is visible."""
        return self.load_verified_payload_mapping_set(
            context, signal_id, request_id,
        ).field_mappings


POSTGRES_INTAKE_PAYLOAD_MAPPING_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_intake_payload_field_mappings",
        statements=(
            """CREATE TABLE tia_intake_payload_field_mappings (
                signal_id TEXT NOT NULL REFERENCES tia_intake_signals(signal_id),
                request_id TEXT NOT NULL,
                payload_path TEXT NOT NULL,
                hypothesis_id TEXT NOT NULL,
                tia_evidence_ids_json TEXT NOT NULL,
                d03_evidence_ids_json TEXT NOT NULL,
                classification TEXT NOT NULL CHECK (
                    classification IN ('public', 'internal', 'business_confidential', 'restricted')
                ),
                business_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (signal_id, request_id, payload_path)
            )""",
            """CREATE INDEX tia_intake_payload_mappings_business_request_idx
                ON tia_intake_payload_field_mappings (business_id, signal_id, request_id)""",
            """CREATE FUNCTION tia_intake_payload_mappings_immutable_guard()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    RAISE EXCEPTION 'TIA_INTAKE_PAYLOAD_MAPPING_IMMUTABLE';
                END;
                $$""",
            """CREATE TRIGGER tia_intake_payload_mappings_no_update
                BEFORE UPDATE OR DELETE ON tia_intake_payload_field_mappings
                FOR EACH ROW EXECUTE FUNCTION tia_intake_payload_mappings_immutable_guard()""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 9 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_intake_payload_field_mappings'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='tia_intake_payload_mappings_business_request_idx'""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
                WHERE tgname='tia_intake_payload_mappings_no_update' AND NOT tgisinternal""",
        ),
    ),
    SchemaMigration(
        version=2,
        name="create_tia_intake_payload_mapping_sets_and_audit_outbox",
        statements=(
            """CREATE TABLE tia_intake_payload_mapping_sets (
                mapping_set_id TEXT PRIMARY KEY,
                signal_id TEXT NOT NULL REFERENCES tia_intake_signals(signal_id),
                request_id TEXT NOT NULL REFERENCES tia_trade_requests(request_id),
                group_id TEXT NOT NULL,
                company_id TEXT,
                business_id TEXT NOT NULL,
                mapping_set_version INTEGER NOT NULL CHECK (mapping_set_version > 0),
                predecessor_mapping_set_id TEXT,
                parent_signal_version INTEGER NOT NULL CHECK (parent_signal_version > 0),
                parent_request_version INTEGER NOT NULL CHECK (parent_request_version > 0),
                payload_sha256 TEXT NOT NULL CHECK (length(payload_sha256) = 64),
                mapping_set_digest TEXT NOT NULL CHECK (length(mapping_set_digest) = 64),
                classification_policy_id TEXT NOT NULL,
                classification_policy_version TEXT NOT NULL,
                source_policy_receipts_json JSONB NOT NULL,
                source_policy_receipts_digest TEXT NOT NULL CHECK (length(source_policy_receipts_digest) = 64),
                created_by TEXT NOT NULL,
                principal_id TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                idempotency_key_digest TEXT NOT NULL CHECK (length(idempotency_key_digest) = 64),
                field_count INTEGER NOT NULL CHECK (field_count > 0),
                UNIQUE (signal_id, request_id, mapping_set_version),
                UNIQUE (business_id, created_by, idempotency_key_digest)
            )""",
            """CREATE INDEX tia_intake_mapping_sets_latest_idx
                ON tia_intake_payload_mapping_sets (signal_id, request_id, mapping_set_version DESC)""",
            """CREATE TABLE tia_intake_payload_mapping_set_fields (
                mapping_set_id TEXT NOT NULL REFERENCES tia_intake_payload_mapping_sets(mapping_set_id),
                payload_path TEXT NOT NULL,
                hypothesis_id TEXT NOT NULL,
                tia_evidence_ids_json JSONB NOT NULL,
                d03_evidence_ids_json JSONB NOT NULL,
                classification TEXT NOT NULL CHECK (classification = 'business_confidential'),
                PRIMARY KEY (mapping_set_id, payload_path)
            )""",
            """CREATE TABLE tia_intake_payload_mapping_audit_outbox (
                outbox_id TEXT PRIMARY KEY,
                mapping_set_id TEXT NOT NULL UNIQUE REFERENCES tia_intake_payload_mapping_sets(mapping_set_id),
                source_system TEXT NOT NULL,
                source_event_id TEXT NOT NULL,
                event_json JSONB NOT NULL,
                event_digest TEXT NOT NULL CHECK (length(event_digest) = 64),
                delivery_state TEXT NOT NULL CHECK (delivery_state IN ('PENDING','DELIVERED','UNKNOWN','QUARANTINED')),
                hold_code TEXT,
                foundation_event_id TEXT,
                created_at TIMESTAMPTZ NOT NULL,
                delivered_at TIMESTAMPTZ,
                UNIQUE (source_system, source_event_id),
                CHECK (
                    (delivery_state = 'PENDING' AND hold_code IS NULL AND foundation_event_id IS NULL AND delivered_at IS NULL)
                    OR (delivery_state = 'DELIVERED' AND hold_code IS NULL AND foundation_event_id = source_event_id AND delivered_at IS NOT NULL)
                    OR (delivery_state IN ('UNKNOWN','QUARANTINED') AND hold_code IS NOT NULL AND foundation_event_id IS NULL AND delivered_at IS NULL)
                )
            )""",
            """CREATE INDEX tia_intake_mapping_outbox_delivery_idx
                ON tia_intake_payload_mapping_audit_outbox (delivery_state, created_at, outbox_id)""",
            """CREATE FUNCTION tia_intake_mapping_set_immutable_guard()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    RAISE EXCEPTION 'TIA_INTAKE_MAPPING_SET_IMMUTABLE';
                END;
                $$""",
            """CREATE TRIGGER tia_intake_mapping_sets_no_update
                BEFORE UPDATE OR DELETE ON tia_intake_payload_mapping_sets
                FOR EACH ROW EXECUTE FUNCTION tia_intake_mapping_set_immutable_guard()""",
            """CREATE TRIGGER tia_intake_mapping_set_fields_no_update
                BEFORE UPDATE OR DELETE ON tia_intake_payload_mapping_set_fields
                FOR EACH ROW EXECUTE FUNCTION tia_intake_mapping_set_immutable_guard()""",
            """CREATE FUNCTION tia_intake_mapping_outbox_guard()
                RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    IF ROW(
                        NEW.outbox_id, NEW.mapping_set_id, NEW.source_system, NEW.source_event_id,
                        NEW.event_json, NEW.event_digest, NEW.created_at
                    ) IS DISTINCT FROM ROW(
                        OLD.outbox_id, OLD.mapping_set_id, OLD.source_system, OLD.source_event_id,
                        OLD.event_json, OLD.event_digest, OLD.created_at
                    ) THEN
                        RAISE EXCEPTION 'TIA_INTAKE_MAPPING_AUDIT_INTENT_IMMUTABLE';
                    END IF;
                    IF OLD.delivery_state IN ('DELIVERED','QUARANTINED')
                       AND NEW.delivery_state IS DISTINCT FROM OLD.delivery_state THEN
                        RAISE EXCEPTION 'TIA_INTAKE_MAPPING_AUDIT_STATE_TERMINAL';
                    END IF;
                    IF OLD.delivery_state = 'PENDING'
                       AND NEW.delivery_state NOT IN ('PENDING','DELIVERED','UNKNOWN','QUARANTINED') THEN
                        RAISE EXCEPTION 'TIA_INTAKE_MAPPING_AUDIT_TRANSITION_INVALID';
                    END IF;
                    IF OLD.delivery_state = 'UNKNOWN'
                       AND NEW.delivery_state NOT IN ('UNKNOWN','PENDING','DELIVERED','QUARANTINED') THEN
                        RAISE EXCEPTION 'TIA_INTAKE_MAPPING_AUDIT_RECONCILIATION_INVALID';
                    END IF;
                    RETURN NEW;
                END;
                $$""",
            """CREATE TRIGGER tia_intake_mapping_outbox_state_guard
                BEFORE UPDATE ON tia_intake_payload_mapping_audit_outbox
                FOR EACH ROW EXECUTE FUNCTION tia_intake_mapping_outbox_guard()""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 21 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_intake_payload_mapping_sets'""",
            """SELECT COUNT(*) = 6 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_intake_payload_mapping_set_fields'""",
            """SELECT COUNT(*) = 11 FROM information_schema.columns
                WHERE table_schema=current_schema()
                  AND table_name='tia_intake_payload_mapping_audit_outbox'""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
                WHERE tgname='tia_intake_mapping_sets_no_update' AND NOT tgisinternal""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
                WHERE tgname='tia_intake_mapping_set_fields_no_update' AND NOT tgisinternal""",
            """SELECT COUNT(*) = 1 FROM pg_trigger
                WHERE tgname='tia_intake_mapping_outbox_state_guard' AND NOT tgisinternal""",
        ),
    ),
)
