"""Structural conformance of TIA PostgreSQL adapters to driver-neutral ports."""

import unittest

from tia.analysis.operational_postgres_repository import PostgreSQLOperationalAssessmentRepository
from tia.analysis.operational_repository_port import OperationalAssessmentRepository
from tia.analysis.postgres_repository import (
    PostgreSQLCommercialAnalysisRepository,
    PostgreSQLRiskReviewRepository,
)
from tia.analysis.repository_port import CommercialAnalysisRepository
from tia.analysis.risk_repository_port import RiskReviewRepository
from tia.companies.postgres_repository import PostgreSQLCounterpartyRepository
from tia.companies.repository import CounterpartyRepository
from tia.discovery.postgres_repository import PostgreSQLDiscoveryRepository
from tia.discovery.repository import DiscoveryRepository
from tia.evidence.postgres_repository import PostgreSQLTIAEvidenceRepository
from tia.evidence.repository import TIAEvidenceRepository
from tia.offers.postgres_repository import PostgreSQLOfferRepository
from tia.offers.repository import OfferRepository
from tia.outreach.postgres_repository import PostgreSQLRFQRepository
from tia.outreach.repository import RFQRepository
from tia.reporting.postgres_repository import PostgreSQLTIAReportRepository
from tia.reporting.repository import TIAReportRepository
from tia.requests.postgres_repository import PostgreSQLTradeRequestRepository
from tia.requests.repository import TradeRequestRepository
from tia.verification.postgres_repository import PostgreSQLVerificationRepository
from tia.verification.repository import VerificationRepository


class TIAPostgreSQLServicePortTests(unittest.TestCase):
    def test_postgresql_adapters_satisfy_driver_neutral_repository_ports(self):
        pairs = (
            (PostgreSQLTradeRequestRepository, TradeRequestRepository),
            (PostgreSQLCounterpartyRepository, CounterpartyRepository),
            (PostgreSQLDiscoveryRepository, DiscoveryRepository),
            (PostgreSQLTIAEvidenceRepository, TIAEvidenceRepository),
            (PostgreSQLVerificationRepository, VerificationRepository),
            (PostgreSQLOfferRepository, OfferRepository),
            (PostgreSQLRFQRepository, RFQRepository),
            (PostgreSQLCommercialAnalysisRepository, CommercialAnalysisRepository),
            (PostgreSQLRiskReviewRepository, RiskReviewRepository),
            (PostgreSQLOperationalAssessmentRepository, OperationalAssessmentRepository),
            (PostgreSQLTIAReportRepository, TIAReportRepository),
        )
        for adapter_type, port_type in pairs:
            with self.subTest(adapter=adapter_type.__name__, port=port_type.__name__):
                self.assertIsInstance(object.__new__(adapter_type), port_type)


if __name__ == "__main__":
    unittest.main()
