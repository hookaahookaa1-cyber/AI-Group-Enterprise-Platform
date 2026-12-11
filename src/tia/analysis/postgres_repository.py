"""Caller-managed PostgreSQL adapters for TIA commercial analyses and manual risk reviews."""
from __future__ import annotations
from typing import Any
from ai_group_platform.schema_migrations import SchemaMigration
from .commercial_codec import dump_commercial_analysis, load_commercial_analysis
from .records import CommercialAnalysisRecord
from .repository_port import CommercialAnalysisAlreadyExists, CommercialAnalysisNotFound
from .risk import RiskReview
from .risk_codec import dump_risk_review, load_risk_review
from .risk_repository_port import RiskReviewAlreadyExists

ANALYSIS_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_commercial_analyses",
        statements=(
            """CREATE TABLE tia_commercial_analyses (
                analysis_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                analyzed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_analysis_request_order
                ON tia_commercial_analyses (business_id, request_id, analyzed_at DESC, analysis_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 6 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_commercial_analyses'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_analysis_request_order'""",
        ),
    ),
)
RISK_REVIEW_POSTGRES_MIGRATIONS = (
    SchemaMigration(
        version=1,
        name="create_tia_offer_risk_reviews",
        statements=(
            """CREATE TABLE tia_offer_risk_reviews (
                review_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                offer_id TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                record_json TEXT NOT NULL
            )""",
            """CREATE INDEX ix_tia_risk_offer_order
                ON tia_offer_risk_reviews (business_id, offer_id, reviewed_at DESC, review_id)""",
        ),
        verification_queries=(
            """SELECT COUNT(*) = 6 FROM information_schema.columns
                WHERE table_schema=current_schema() AND table_name='tia_offer_risk_reviews'""",
            """SELECT COUNT(*) = 1 FROM pg_indexes WHERE schemaname=current_schema()
                AND indexname='ix_tia_risk_offer_order'""",
        ),
    ),
)

class PostgreSQLCommercialAnalysisRepository:
    """Immutable analysis snapshot storage; all transaction control belongs to caller."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: CommercialAnalysisRecord) -> CommercialAnalysisRecord:
        if not isinstance(item, CommercialAnalysisRecord):
            raise TypeError("item must be a CommercialAnalysisRecord")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_commercial_analyses
                   (analysis_id, group_id, business_id, request_id, analyzed_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING analysis_id""",
                (item.analysis_id, item.scope.group_id, item.scope.business_id,
                 item.request_id, item.analyzed_at, dump_commercial_analysis(item)),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise CommercialAnalysisAlreadyExists(item.analysis_id)
        return item

    def get_for_business(self, analysis_id: str, *, business_id: str) -> CommercialAnalysisRecord:
        with self._connection.cursor() as cur:
            cur.execute("SELECT record_json FROM tia_commercial_analyses WHERE analysis_id=%s AND business_id=%s",
                        (analysis_id, business_id))
            row = cur.fetchone()
        if row is None:
            raise CommercialAnalysisNotFound(analysis_id)
        return load_commercial_analysis(row[0])

    def list_for_request(self, request_id: str, *, business_id: str, limit: int = 100) -> tuple[CommercialAnalysisRecord, ...]:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_commercial_analyses
                WHERE request_id=%s AND business_id=%s
                ORDER BY analyzed_at DESC, analysis_id LIMIT %s""",
                (request_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(load_commercial_analysis(row[0]) for row in rows)

class PostgreSQLRiskReviewRepository:
    """Manual, evidence-backed risk records; no scoring or legal determination."""
    def __init__(self, connection: Any) -> None:
        if not callable(getattr(connection, "cursor", None)):
            raise TypeError("A caller-managed psycopg connection is required")
        self._connection = connection

    @property
    def connection(self):
        return self._connection

    def add(self, item: RiskReview) -> RiskReview:
        if not isinstance(item, RiskReview):
            raise TypeError("item must be a RiskReview")
        with self._connection.cursor() as cur:
            cur.execute(
                """INSERT INTO tia_offer_risk_reviews
                   (review_id, group_id, business_id, offer_id, reviewed_at, record_json)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT DO NOTHING RETURNING review_id""",
                (item.review_id, item.scope.group_id, item.scope.business_id,
                 item.offer_id, item.reviewed_at, dump_risk_review(item)),
            )
            inserted = cur.fetchone()
        if inserted is None:
            raise RiskReviewAlreadyExists(item.review_id)
        return item

    def list_for_offer(self, offer_id: str, *, business_id: str, limit: int = 100) -> tuple[RiskReview, ...]:
        if not isinstance(offer_id, str) or not offer_id.strip():
            raise ValueError("offer_id is required")
        if not isinstance(business_id, str) or not business_id.strip():
            raise ValueError("business_id is required")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self._connection.cursor() as cur:
            cur.execute("""SELECT record_json FROM tia_offer_risk_reviews
                WHERE offer_id=%s AND business_id=%s
                ORDER BY reviewed_at DESC, review_id LIMIT %s""",
                (offer_id, business_id, limit))
            rows = cur.fetchall()
        return tuple(load_risk_review(row[0]) for row in rows)
