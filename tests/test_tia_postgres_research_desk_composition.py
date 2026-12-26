"""PostgreSQL TIA composition must wire the default governed Research Desk."""
import unittest
from types import SimpleNamespace

from tia.discovery.research_desk import TIAResearchDeskService
from tia.discovery.research_desk_inputs import ReferenceOnlyTIAResearchDeskInputsProvider
from tia.postgres_runtime import build_postgres_tia_composition


class NoSQLConnection:
    def cursor(self):
        raise AssertionError("composition must not execute SQL")


class PostgreSQLResearchDeskCompositionTests(unittest.TestCase):
    def test_postgres_runtime_composes_reference_only_research_desk_when_d03_is_not_configured(self):
        connection = NoSQLConnection()
        foundation = SimpleNamespace(repository=SimpleNamespace(connection=connection))
        composition = build_postgres_tia_composition(
            connection, foundation_application=foundation,
        )
        service = composition.tia_application.research_desk_service
        self.assertIsInstance(service, TIAResearchDeskService)
        self.assertIsInstance(
            service._inputs_provider, ReferenceOnlyTIAResearchDeskInputsProvider,
        )

    def test_postgres_runtime_accepts_explicit_research_desk_service(self):
        connection = NoSQLConnection()
        foundation = SimpleNamespace(repository=SimpleNamespace(connection=connection))
        service = TIAResearchDeskService(SimpleNamespace(load=lambda *args, **kwargs: None))
        composition = build_postgres_tia_composition(
            connection, foundation_application=foundation,
            research_desk_service=service,
        )
        self.assertIs(composition.tia_application.research_desk_service, service)


if __name__ == "__main__":
    unittest.main()
