import unittest
from types import SimpleNamespace

from tia.agents.postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.postgres_runtime import build_postgres_tia_agent_runtime
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository


class FakeConnection:
    def __init__(self):
        self.info = SimpleNamespace(transaction_status=0)

    def cursor(self):
        raise AssertionError("composition must not issue SQL")

    def transaction(self):
        raise AssertionError("composition must not own transaction boundaries")


class FakeWorkforcePort:
    def __init__(self, connection):
        self.connection = connection

    def get_worker_directory_record(self, employee_id):
        raise AssertionError("read only when a task is claimed")

    def resolve_principal_ref(self, worker_id):
        raise AssertionError("read only when a task is claimed")

    def has_active_assignment(self, employee_id, *, scope, allowed_role_ids):
        raise AssertionError("read only when a task is claimed")

    def list_active_business_scopes(self, employee_id, *, role_id):
        raise AssertionError("read only when recovery is invoked")

    def refresh_read_model(self):
        return None


class FakeCapabilityRepository:
    def __init__(self, connection):
        self.connection = connection

    def get(self, employee_id):
        raise AssertionError("read only when a task is claimed")

    def active_task_count(self, employee_id, scope):
        raise AssertionError("read only when a task is claimed")

    def reserve_task_slot(self, **kwargs):
        raise AssertionError("write only when a task is claimed")

    def release_task_slot(self, task_id, **kwargs):
        raise AssertionError("write only when a task completes")


class FakeExecutor:
    def __init__(self, ledger, guard):
        self.invocation_ledger = ledger
        self.model_usage_guard = guard


class FakeFoundationAuditRepository:
    def __init__(self, connection):
        self.connection = connection

    def append_audit_once(self, event):
        raise AssertionError("audit delivery occurs only when explicitly run")

    def lookup_audit_event(self, expected):
        raise AssertionError("audit delivery occurs only when explicitly run")


class FakeFoundationAuthorization:
    def authenticate_virtual_agent(self, credential, *, role_id, scope):
        raise AssertionError("credentials must not be requested during composition")

    def check_scope_access_as(self, context, *, permission, scope):
        raise AssertionError("authorization occurs per task")

    def revoke_current_session_as(self, context, *, reason):
        raise AssertionError("authorization occurs per task")


class FakeCredentials:
    def get_credential(self, role_id):
        raise AssertionError("credentials must not be requested during composition")

    def get_credential_for_worker(self, worker_id, role_id):
        raise AssertionError("credentials must not be requested during composition")


def build_dependencies():
    connection = FakeConnection()
    store = PostgreSQLAgentTaskStore(connection)
    ledger = PostgreSQLModelInvocationLedger.__new__(PostgreSQLModelInvocationLedger)
    ledger._connection = connection
    guard = PostgreSQLModelUsageGuard.__new__(PostgreSQLModelUsageGuard)
    guard.connection = connection
    profiles = PostgreSQLAgentCapabilityRepository.__new__(PostgreSQLAgentCapabilityRepository)
    profiles._connection = connection
    workforce = FakeWorkforcePort(connection)
    executor = FakeExecutor(ledger, guard)
    return connection, store, ledger, guard, profiles, workforce, executor


class PostgreSQLRuntimeCompositionTests(unittest.TestCase):
    def test_composes_worker_only_runtime_without_sql_or_credential_access(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        runtime = build_postgres_tia_agent_runtime(
            connection,
            store=store,
            foundation_authorization=FakeFoundationAuthorization(),
            credential_provider=FakeCredentials(),
            executor=executor,
            model_invocation_ledger=ledger,
            model_usage_guard=guard,
            capability_repository=profiles,
            foundation_workforce_port=workforce,
        )
        self.assertIs(runtime.worker.store, store)
        self.assertIs(runtime.worker.executor, executor)
        self.assertIs(runtime.worker.authorizer, runtime.authorizer)
        self.assertIs(runtime.store.workforce_candidate_resolver.foundation_workforce_port, workforce)
        self.assertIs(runtime.store.workforce_candidate_resolver.profile_repository, profiles)
        self.assertIs(runtime.model_invocation_ledger, ledger)
        self.assertIs(runtime.model_usage_guard, guard)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")
        self.assertFalse(runtime.model_usage_audit_delivery_configured)
        self.assertFalse(hasattr(runtime, "tool_broker"))


    def test_composes_model_usage_relay_only_with_separate_foundation_connection(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        foundation_connection = FakeConnection()
        repository = FakeFoundationAuditRepository(foundation_connection)
        runtime = build_postgres_tia_agent_runtime(
            connection,
            store=store,
            foundation_authorization=FakeFoundationAuthorization(),
            credential_provider=FakeCredentials(),
            executor=executor,
            model_invocation_ledger=ledger,
            model_usage_guard=guard,
            capability_repository=profiles,
            foundation_workforce_port=workforce,
            foundation_audit_repository=repository,
        )
        self.assertTrue(runtime.model_usage_audit_delivery_configured)
        self.assertIs(runtime.model_usage_audit_relay.connection, connection)
        self.assertIs(runtime.model_usage_audit_relay.repository, repository)

    def test_rejects_foundation_audit_repository_on_source_connection(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        repository = FakeFoundationAuditRepository(connection)
        with self.assertRaisesRegex(ValueError, "separate authoritative connection"):
            build_postgres_tia_agent_runtime(
                connection,
                store=store,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                executor=executor,
                model_invocation_ledger=ledger,
                model_usage_guard=guard,
                capability_repository=profiles,
                foundation_workforce_port=workforce,
                foundation_audit_repository=repository,
            )

    def test_failed_optional_relay_validation_does_not_mutate_injected_store(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        repository = FakeFoundationAuditRepository(FakeConnection())
        repository.lookup_audit_event = None

        with self.assertRaisesRegex(ValueError, "exact event-ID lookup"):
            build_postgres_tia_agent_runtime(
                connection,
                store=store,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                executor=executor,
                model_invocation_ledger=ledger,
                model_usage_guard=guard,
                capability_repository=profiles,
                foundation_workforce_port=workforce,
                foundation_audit_repository=repository,
            )

        self.assertIsNone(store.workforce_candidate_resolver)
        self.assertFalse(store.require_governed_candidate_resolution)
        self.assertFalse(store.allow_initial_alternate_claims)

    def test_rejects_foundation_audit_repository_on_source_connection_without_mutation(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        repository = FakeFoundationAuditRepository(connection)

        with self.assertRaisesRegex(ValueError, "separate authoritative connection"):
            build_postgres_tia_agent_runtime(
                connection,
                store=store,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                executor=executor,
                model_invocation_ledger=ledger,
                model_usage_guard=guard,
                capability_repository=profiles,
                foundation_workforce_port=workforce,
                foundation_audit_repository=repository,
            )

        self.assertIsNone(store.workforce_candidate_resolver)
        self.assertFalse(store.require_governed_candidate_resolution)
        self.assertFalse(store.allow_initial_alternate_claims)

    def test_rejects_split_model_ledger_connection(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        other = PostgreSQLModelInvocationLedger.__new__(PostgreSQLModelInvocationLedger)
        other._connection = FakeConnection()
        executor.invocation_ledger = other
        with self.assertRaisesRegex(ValueError, "exact model invocation ledger"):
            build_postgres_tia_agent_runtime(
                connection,
                store=store,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                executor=executor,
                model_invocation_ledger=ledger,
                model_usage_guard=guard,
                capability_repository=profiles,
                foundation_workforce_port=workforce,
            )

    def test_rejects_split_workforce_connection(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        workforce.connection = FakeConnection()
        with self.assertRaisesRegex(ValueError, "Foundation workforce port"):
            build_postgres_tia_agent_runtime(
                connection,
                store=store,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                executor=executor,
                model_invocation_ledger=ledger,
                model_usage_guard=guard,
                capability_repository=profiles,
                foundation_workforce_port=workforce,
            )


if __name__ == "__main__":
    unittest.main()
