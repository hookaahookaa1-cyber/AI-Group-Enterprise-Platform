"""Shared SQLite/PostgreSQL conformance for calculation-input evidence mappings."""
import os
import sqlite3
import unittest
from datetime import datetime, timezone
from uuid import uuid4

DSN = os.environ.get("AI_GROUP_POSTGRES_DSN")
try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.postgres_schema_migrations import PostgresSchemaMigrationRunner
from group_foundation.models import Scope
from tia.provenance.models import (
    AnalysisInputEvidenceLink, AnalysisInputKind, FieldMappingState,
)
from tia.provenance.postgres_repository import (
    ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
    PostgreSQLAnalysisInputEvidenceLinkRepository,
)
from tia.provenance.repository import (
    AnalysisInputEvidenceLinkAlreadyExists, AnalysisInputEvidenceLinkRepository,
)
from tia.provenance.sqlite_repository import SQLiteAnalysisInputEvidenceLinkRepository
from tia.research_integration.contracts import D03EvidenceStatus
from tia.provenance.d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from tia.provenance.d03_receipt_binding_repository import (
    TIAEvidenceD03ReceiptBindingAlreadyExists,
    TIAEvidenceD03ReceiptBindingRepository,
)
from tia.provenance.postgres_d03_receipt_binding_repository import (
    TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS,
    PostgreSQLTIAEvidenceD03ReceiptBindingRepository,
)
from tia.provenance.sqlite_d03_receipt_binding_repository import (
    SQLiteTIAEvidenceD03ReceiptBindingRepository,
)


def link(link_id="AIEL-001", *, business_id="BUS-TIA", offer_version=1, input_key="freight"):
    return AnalysisInputEvidenceLink(
        link_id=link_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        offer_id="OFF-001",
        offer_version=offer_version,
        input_key=input_key,
        input_kind=AnalysisInputKind.FREIGHT,
        input_value_snapshot="100",
        evidence_id="EV-FREIGHT-001",
        source_locator="https://carrier.example/quote#freight",
        extraction_method="owner_reviewed_quote_field_mapping",
        linked_by="EMP-001",
        linked_at="2026-12-25T10:00:00Z",
        unit="per_tonne",
        currency="USD",
        base_currency="USD",
        state=FieldMappingState.MAPPING_REVIEWED,
        mapping_reviewed_by="EMP-001",
        mapping_reviewed_at="2026-12-25T10:01:00Z",
    )


class AnalysisInputEvidenceConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, AnalysisInputEvidenceLinkRepository)

    def test_append_and_exact_offer_version_readback(self):
        item = link()
        self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            ),
            (item,),
        )
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=2,
            ),
            (),
        )

    def test_duplicate_link_identity_is_rejected_without_poisoning_transaction(self):
        item = link()
        self.repository.add(item)
        with self.assertRaises(AnalysisInputEvidenceLinkAlreadyExists):
            self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.assertEqual(
            self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            ),
            (item,),
        )

    def test_one_evidence_mapping_per_input_and_offer_version(self):
        self.repository.add(link("AIEL-UNIQUE-001"))
        with self.assertRaises(AnalysisInputEvidenceLinkAlreadyExists):
            self.repository.add(link("AIEL-UNIQUE-002"))
        self.assertEqual(
            ("AIEL-UNIQUE-001",),
            tuple(item.link_id for item in self.repository.list_for_offer(
                "OFF-001", business_id="BUS-TIA", offer_version=1,
            )),
        )

    def test_business_offer_version_and_input_key_isolation(self):
        values = (
            link(),
            link("AIEL-002", business_id="BUS-OTHER"),
            link("AIEL-003", offer_version=2),
            link("AIEL-004", input_key="insurance"),
        )
        for item in values:
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-OTHER", offer_version=1),
            (values[1],),
        )
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=2),
            (values[2],),
        )
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=1),
            (values[0], values[3]),
        )

    def test_repository_never_commits_caller_owned_transaction(self):
        self.connection.execute("BEGIN")
        item = link("AIEL-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertEqual(
            self.repository.list_for_offer("OFF-001", business_id="BUS-TIA", offer_version=1),
            (),
        )


class SQLiteAnalysisInputEvidenceConformanceTests(AnalysisInputEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteAnalysisInputEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLAnalysisInputEvidenceConformanceTests(AnalysisInputEvidenceConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_analysis_input_evidence_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.analysis-input-evidence-links",
            ANALYSIS_INPUT_EVIDENCE_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLAnalysisInputEvidenceLinkRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


# D03 receipt binding repository conformance shares this disposable PostgreSQL
# workflow so the new migration, append-only behavior and exact Business reads
# are exercised against both supported adapters.
from datetime import datetime, timezone

from tia.research_integration.contracts import D03EvidenceStatus
from tia.provenance.d03_receipt_binding import TIAEvidenceD03ReceiptBinding
from tia.provenance.d03_receipt_binding_repository import (
    TIAEvidenceD03ReceiptBindingAlreadyExists,
    TIAEvidenceD03ReceiptBindingRepository,
)
from tia.provenance.postgres_d03_receipt_binding_repository import (
    TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS,
    PostgreSQLTIAEvidenceD03ReceiptBindingRepository,
)
from tia.provenance.sqlite_d03_receipt_binding_repository import (
    SQLiteTIAEvidenceD03ReceiptBindingRepository,
)


def receipt_binding(binding_id="BIND-001", *, business_id="BUS-TIA", tia_evidence_id="TIA-EVD-001"):
    return TIAEvidenceD03ReceiptBinding(
        binding_id=binding_id,
        scope=Scope("GRP-001", company_id="COMP-001", business_id=business_id),
        tia_evidence_id=tia_evidence_id,
        d03_evidence_id="D03-EVD-001",
        d03_evidence_version=3,
        d03_evidence_status=D03EvidenceStatus.VERIFIED,
        d03_project_id="D03-PROJECT-001",
        d03_source_id="D03-SOURCE-001",
        d03_source_record_version=7,
        d03_source_version_label="registry-revision-7",
        source_url="https://registry.example/record/1",
        document_ref="foundation-evidence://BUS-TIA/object-1",
        content_hash="a" * 64,
        size_bytes=812,
        storage_verifier_id="foundation-filesystem-reader-v1",
        verification_ref="verification:D03-EVD-001:3",
        policy_verification_ref="policy:source-7",
        transfer_authorization_ref="transfer:decision-1",
        purpose="model_processing",
        destination_class="unpaid_external_model",
        verified_at=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc),
    )


class D03ReceiptBindingConformanceMixin:
    def test_repository_implements_provider_neutral_port(self):
        self.assertIsInstance(self.repository, TIAEvidenceD03ReceiptBindingRepository)

    def test_append_and_exact_business_scoped_readback(self):
        item = receipt_binding()
        self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_tia_evidence(
                "TIA-EVD-001", business_id="BUS-TIA",
            ),
            (item,),
        )
        self.assertEqual(
            self.repository.list_for_tia_evidence(
                "TIA-EVD-001", business_id="BUS-OTHER",
            ),
            (),
        )
        self.assertEqual(
            self.repository.list_for_business(business_id="BUS-TIA"),
            (item,),
        )

    def test_duplicate_binding_identity_is_rejected(self):
        item = receipt_binding()
        self.repository.add(item)
        with self.assertRaises(TIAEvidenceD03ReceiptBindingAlreadyExists):
            self.repository.add(item)
        self.assertEqual(
            self.repository.list_for_tia_evidence(
                "TIA-EVD-001", business_id="BUS-TIA",
            ),
            (item,),
        )

    def test_same_tia_evidence_can_keep_immutable_d03_version_history(self):
        first = receipt_binding("BIND-V3")
        second = receipt_binding("BIND-V4")
        from dataclasses import replace
        second = replace(
            second,
            d03_evidence_version=4,
            d03_evidence_id="D03-EVD-002",
            document_ref="foundation-evidence://BUS-TIA/object-2",
            content_hash="b" * 64,
            verified_at=datetime(2026, 12, 25, 11, 0, tzinfo=timezone.utc),
        )
        self.repository.add(first)
        self.repository.add(second)
        records = self.repository.list_for_tia_evidence(
            "TIA-EVD-001", business_id="BUS-TIA",
        )
        self.assertEqual({item.binding_id for item in records}, {"BIND-V3", "BIND-V4"})
        self.assertEqual({item.d03_evidence_version for item in records}, {3, 4})

    def test_repository_never_commits_caller_owned_transaction(self):
        if isinstance(self.connection, sqlite3.Connection):
            self.connection.execute("BEGIN")
        else:
            self.connection.execute("SELECT 1")
        item = receipt_binding("BIND-ROLLBACK")
        self.repository.add(item)
        self.assertTrue(self.transaction_is_active())
        self.connection.rollback()
        self.assertEqual(
            self.repository.list_for_tia_evidence(
                "TIA-EVD-001", business_id="BUS-TIA",
            ),
            (),
        )


class SQLiteD03ReceiptBindingConformanceTests(D03ReceiptBindingConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.repository = SQLiteTIAEvidenceD03ReceiptBindingRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def transaction_is_active(self):
        return self.connection.in_transaction


@unittest.skipUnless(DSN and psycopg, "requires psycopg and AI_GROUP_POSTGRES_DSN")
class PostgreSQLD03ReceiptBindingConformanceTests(D03ReceiptBindingConformanceMixin, unittest.TestCase):
    def setUp(self):
        self.schema = "tia_d03_receipt_binding_" + uuid4().hex
        with psycopg.connect(DSN) as admin:
            admin.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection = psycopg.connect(DSN)
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        PostgresSchemaMigrationRunner(self.connection).apply(
            "tia.d03-receipt-bindings",
            TIA_D03_RECEIPT_BINDING_POSTGRES_MIGRATIONS,
        )
        self.repository = PostgreSQLTIAEvidenceD03ReceiptBindingRepository(self.connection)

    def tearDown(self):
        self.connection.close()
        with psycopg.connect(DSN) as admin:
            admin.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')

    def transaction_is_active(self):
        return self.connection.info.transaction_status.name in ("INTRANS", "INERROR")


class D03ReceiptBindingMigrationPlanTests(unittest.TestCase):
    def test_receipt_binding_store_is_in_the_business_migration_plan_before_rls(self):
        from tia.postgres_migrations import (
            TIA_BUSINESS_POSTGRES_MIGRATION_PLAN,
            TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS,
        )
        components = tuple(name for name, _ in TIA_BUSINESS_POSTGRES_MIGRATION_PLAN)
        self.assertIn("tia.d03-receipt-bindings", components)
        self.assertLess(
            components.index("tia.d03-receipt-bindings"),
            components.index("tia.business-security"),
        )
        security = TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS
        self.assertEqual(security[-1].version, 4)
        self.assertEqual(
            security[-1].name,
            "enable_rls_for_tia_d03_receipt_bindings",
        )
        self.assertEqual(
            security[-1].statements,
            ("ALTER TABLE tia_d03_receipt_bindings ENABLE ROW LEVEL SECURITY",),
        )


if __name__ == "__main__":
    unittest.main()
