"""PostgreSQL TIA composition must wire the default governed Research Desk."""
import unittest
from types import SimpleNamespace

from tia.discovery.research_desk import TIAResearchDeskService
from tia.discovery.research_desk_inputs import (
    D03BackedTIAResearchDeskInputsProvider,
    ReferenceOnlyTIAResearchDeskInputsProvider,
)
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

    def test_postgres_runtime_uses_d03_backed_provider_when_both_authorized_ports_are_composed(self):
        connection = NoSQLConnection()

        class D03Service:
            def read_source_retrieval_grant(self, *args, **kwargs):
                raise AssertionError("composition must not perform D03 reads")

            def read_approved_source(self, *args, **kwargs):
                raise AssertionError("composition must not perform D03 reads")

        class ProjectLinks:
            def __init__(self, connection):
                self.connection = connection

            def list_for_request(self, *, request_id, scope):
                return ()

        foundation = SimpleNamespace(repository=SimpleNamespace(connection=connection))
        composition = build_postgres_tia_composition(
            connection, foundation_application=foundation,
            d03_research_application_service=D03Service(),
            research_project_links=ProjectLinks(connection),
        )
        self.assertIsInstance(
            composition.tia_application.research_desk_service._inputs_provider,
            D03BackedTIAResearchDeskInputsProvider,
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
