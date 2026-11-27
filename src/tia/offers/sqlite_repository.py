"""Business-scoped SQLite reference repository for supplier offers."""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from group_foundation.models import Scope

from .models import Offer, OfferQualitySpec, OfferStatus


class OfferRepositoryError(RuntimeError):
    pass


class OfferAlreadyExists(OfferRepositoryError):
    pass


class OfferNotFound(OfferRepositoryError):
    pass


class OfferConcurrencyConflict(OfferRepositoryError):
    pass


class SQLiteOfferRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("A caller-managed sqlite3.Connection is required")
        self._connection = connection
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tia_supplier_offers (
                offer_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                counterparty_id TEXT NOT NULL,
                source_reference TEXT NOT NULL,
                status TEXT NOT NULL,
                version INTEGER NOT NULL,
                record_json TEXT NOT NULL,
                UNIQUE (business_id, request_id, counterparty_id, source_reference)
            )
            """
        )

    @staticmethod
    def _dump(item: Offer) -> str:
        return json.dumps({
            "offer_id": item.offer_id,
            "request_id": item.request_id,
            "counterparty_id": item.counterparty_id,
            "scope": {
                "group_id": item.scope.group_id,
                "company_id": item.scope.company_id,
                "business_id": item.scope.business_id,
            },
            "source_reference": item.source_reference,
            "quoted_at": item.quoted_at,
            "price_per_tonne": str(item.price_per_tonne),
            "currency": item.currency,
            "quantity_min_tonnes": str(item.quantity_min_tonnes),
            "quantity_max_tonnes": str(item.quantity_max_tonnes),
            "incoterm_code": item.incoterm_code,
            "incoterm_version": item.incoterm_version,
            "delivery_port": item.delivery_port,
            "quality_specs": [
                {"key": x.key, "value": x.value, "unit": x.unit}
                for x in item.quality_specs
            ],
            "source_evidence_ids": list(item.source_evidence_ids),
            "created_by": item.created_by,
            "created_at": item.created_at,
            "original_price_text": item.original_price_text,
            "valid_until": item.valid_until,
            "payment_terms": item.payment_terms,
            "lead_time_days": item.lead_time_days,
            "open_questions": list(item.open_questions),
            "updated_at": item.updated_at,
            "version": item.version,
            "status": item.status.value,
        }, separators=(",", ":"), sort_keys=True)

    @staticmethod
    def _load(raw: str) -> Offer:
        data = json.loads(raw)
        scope = data["scope"]
        return Offer(
            offer_id=data["offer_id"],
            request_id=data["request_id"],
            counterparty_id=data["counterparty_id"],
            scope=Scope(
                scope["group_id"], company_id=scope.get("company_id"),
                business_id=scope.get("business_id"),
            ),
            source_reference=data["source_reference"],
            quoted_at=data["quoted_at"],
            price_per_tonne=Decimal(data["price_per_tonne"]),
            currency=data["currency"],
            quantity_min_tonnes=Decimal(data["quantity_min_tonnes"]),
            quantity_max_tonnes=Decimal(data["quantity_max_tonnes"]),
            incoterm_code=data["incoterm_code"],
            incoterm_version=data["incoterm_version"],
            delivery_port=data["delivery_port"],
            quality_specs=tuple(
                OfferQualitySpec(**item) for item in data["quality_specs"]
            ),
            source_evidence_ids=tuple(data["source_evidence_ids"]),
            created_by=data["created_by"],
            created_at=data["created_at"],
            original_price_text=data.get("original_price_text", ""),
            valid_until=data.get("valid_until"),
            payment_terms=data.get("payment_terms", ""),
            lead_time_days=data.get("lead_time_days"),
            open_questions=tuple(data.get("open_questions", ())),
            updated_at=data.get("updated_at", ""),
            version=data["version"],
            status=OfferStatus(data["status"]),
        )

    def create(self, item: Offer) -> Offer:
        if not isinstance(item, Offer):
            raise TypeError("item must be an Offer")
        if item.version != 1:
            raise ValueError("New offers must start at version 1")
        try:
            self._connection.execute(
                """
                INSERT INTO tia_supplier_offers
                    (offer_id, group_id, business_id, request_id, counterparty_id,
                     source_reference, status, version, record_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.offer_id, item.scope.group_id, item.scope.business_id,
                    item.request_id, item.counterparty_id, item.source_reference,
                    item.status.value, item.version, self._dump(item),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise OfferAlreadyExists(item.offer_id) from exc
        return item

    def get_for_business(self, offer_id: str, *, business_id: str) -> Offer:
        row = self._connection.execute(
            "SELECT record_json FROM tia_supplier_offers WHERE offer_id = ? AND business_id = ?",
            (offer_id, business_id),
        ).fetchone()
        if row is None:
            raise OfferNotFound(offer_id)
        return self._load(row[0])

    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 200) -> tuple[Offer, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = self._connection.execute(
            """
            SELECT record_json FROM tia_supplier_offers
             WHERE request_id = ? AND business_id = ?
             ORDER BY quoted_at, offer_id
             LIMIT ?
            """,
            (request_id, business_id, limit),
        ).fetchall()
        return tuple(self._load(row[0]) for row in rows)

    def save(self, item: Offer, *, expected_version: int) -> Offer:
        if not isinstance(item, Offer):
            raise TypeError("item must be an Offer")
        if isinstance(expected_version, bool) or not isinstance(expected_version, int) or expected_version < 1:
            raise ValueError("expected_version must be a positive integer")
        if item.version != expected_version + 1:
            raise ValueError("Updated offer version must be expected_version + 1")
        current = self.get_for_business(item.offer_id, business_id=item.scope.business_id)
        if (
            current.scope != item.scope
            or current.request_id != item.request_id
            or current.counterparty_id != item.counterparty_id
            or current.source_reference != item.source_reference
            or current.created_by != item.created_by
        ):
            raise ValueError("Offer scope, request, counterparty, source and creator are immutable")
        cursor = self._connection.execute(
            """
            UPDATE tia_supplier_offers
               SET status = ?, version = ?, record_json = ?
             WHERE offer_id = ? AND business_id = ? AND version = ?
            """,
            (
                item.status.value, item.version, self._dump(item),
                item.offer_id, item.scope.business_id, expected_version,
            ),
        )
        if cursor.rowcount == 0:
            raise OfferConcurrencyConflict(item.offer_id)
        return item
