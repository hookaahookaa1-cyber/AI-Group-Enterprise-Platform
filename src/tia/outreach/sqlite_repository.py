"""Local SQLite reference persistence for RFQ drafts."""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from group_foundation.models import Scope

from .models import RFQDraft, RFQStatus


class RFQRepositoryError(RuntimeError):
    pass


class RFQAlreadyExists(RFQRepositoryError):
    pass


class RFQNotFound(RFQRepositoryError):
    pass


class RFQConcurrencyConflict(RFQRepositoryError):
    pass


class SQLiteRFQRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_rfq_drafts (
                rfq_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def _dump(item: RFQDraft) -> str:
        return json.dumps({
            "rfq_id": item.rfq_id,
            "request_id": item.request_id,
            "counterparty_id": item.counterparty_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "subject": item.subject,
            "body": item.body,
            "requested_quantity_tonnes": str(item.requested_quantity_tonnes),
            "requested_delivery_terms": item.requested_delivery_terms,
            "destination_port": item.destination_port,
            "requested_documents": list(item.requested_documents),
            "open_questions": list(item.open_questions),
            "created_by": item.created_by,
            "created_at": item.created_at,
            "reply_by": item.reply_by,
            "updated_at": item.updated_at,
            "version": item.version,
            "status": item.status.value,
            "approval_request_id": item.approval_request_id,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> RFQDraft:
        data = json.loads(raw)
        scope = data["scope"]
        return RFQDraft(
            rfq_id=data["rfq_id"],
            request_id=data["request_id"],
            counterparty_id=data["counterparty_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            subject=data["subject"],
            body=data["body"],
            requested_quantity_tonnes=Decimal(data["requested_quantity_tonnes"]),
            requested_delivery_terms=data["requested_delivery_terms"],
            destination_port=data["destination_port"],
            requested_documents=tuple(data["requested_documents"]),
            open_questions=tuple(data["open_questions"]),
            created_by=data["created_by"],
            created_at=data["created_at"],
            reply_by=data.get("reply_by"),
            updated_at=data.get("updated_at", ""),
            version=data["version"],
            status=RFQStatus(data["status"]),
            approval_request_id=data.get("approval_request_id"),
        )

    def create(self, item: RFQDraft) -> RFQDraft:
        if not isinstance(item, RFQDraft):
            raise TypeError("item must be an RFQDraft")
        if item.version != 1:
            raise ValueError("New RFQ drafts must start at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_rfq_drafts
                    (rfq_id, group_id, business_id, request_id, counterparty_id,
                     status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.rfq_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.counterparty_id, item.status.value,
                    item.version, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise RFQAlreadyExists(item.rfq_id) from exc
        return item

    def get_for_business(self, rfq_id: str, *, business_id: str) -> RFQDraft:
        row = self._connection.execute(
            "SELECT record_json FROM tia_rfq_drafts WHERE rfq_id = ? AND business_id = ?",
            (rfq_id, business_id),
        ).fetchone()
        if row is None:
            raise RFQNotFound(rfq_id)
        return self._load(row[0])

    def save(self, item: RFQDraft, *, expected_version: int) -> RFQDraft:
        if not isinstance(item, RFQDraft):
            raise TypeError("item must be an RFQDraft")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if item.version != expected_version + 1:
            raise ValueError("Updated RFQ version must be expected_version + 1")
        current = self.get_for_business(item.rfq_id, business_id=item.scope.business_id)
        if (
            current.scope != item.scope
            or current.request_id != item.request_id
            or current.counterparty_id != item.counterparty_id
            or current.created_by != item.created_by
        ):
            raise ValueError("RFQ scope, request, counterparty and creator are immutable")
        cursor = self._connection.execute(
            """
            UPDATE tia_rfq_drafts
               SET status = ?, version = ?, record_json = ?
             WHERE rfq_id = ? AND business_id = ? AND version = ?
            """,
            (
                item.status.value, item.version, self._dump(item),
                item.rfq_id, item.scope.business_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise RFQConcurrencyConflict(item.rfq_id)
        return item

    def list_for_request(
        self, request_id: str, *, business_id: str, limit: int = 100,
    ) -> tuple[RFQDraft, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_rfq_drafts
             WHERE request_id = ? AND business_id = ?
             ORDER BY rfq_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)

    def list_for_business(self, business_id: str, *, limit: int = 100) -> tuple[RFQDraft, ...]:
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_rfq_drafts
             WHERE business_id = ? ORDER BY rfq_id LIMIT ?
            """,
            (business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)
