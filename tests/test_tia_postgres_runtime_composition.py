import unittest
from types import SimpleNamespace

from ai_group_platform.incidents import IncidentSeverity
from ai_group_platform.postgres_incidents import PostgreSQLIncidentRegistry
from ai_group_platform.postgres_internal_notifications import PostgreSQLInternalNotificationInbox
from ai_group_platform.postgres_usage import PostgreSQLProviderUsageGuard
from tia.agents.postgres_invocation_ledger import PostgreSQLTIAToolInvocationLedger
from tia.agents.postgres_model_invocation_ledger import PostgreSQLModelInvocationLedger
from tia.agents.postgres_model_usage_governance import PostgreSQLModelUsageGuard
from tia.agents.foundation_authorizer import FoundationAgentCapabilityAuthorizer
from tia.agents.postgres_tool_broker import build_postgres_tia_tool_broker
from tia.agents.tool_broker import ToolRegistry, ToolSpec, ToolEffect
from tia.agents.postgres_runtime import (
    build_postgres_tia_agent_runtime,
    build_postgres_tia_incident_projection_components,
    manage_postgres_tia_agent_runtime,
)
from tia.agents.postgres_task_store import PostgreSQLAgentTaskStore
from tia.agents.postgres_task_provenance import (
    PostgreSQLD03TaskProvenanceComposition,
    PostgreSQLTaskPayloadProvenancePlanStore,
)
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository
from tia.agents.worker_runner import validate_managed_runtime


class FakeConnection:
    def __init__(self):
        self.info = SimpleNamespace(transaction_status=0)

    def cursor(self):
        raise AssertionError("composition must not issue SQL")

    def execute(self, *args, **kwargs):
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

    def append(self, envelope, *, transaction_ref=None):
        raise AssertionError("typed audit delivery occurs only when explicitly run")

    def read_exact(self, expected):
        raise AssertionError("typed audit read-back occurs only when explicitly run")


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


class FakeContextVerifier:
    def verify(self, context): return context


class FakeScopedAuthorizer:
    def require_scope(self, employee_id, permission, scope): return None


class FakeQueueMembership:
    def __init__(self, workforce): self.assignment_verifier = workforce
    def is_configured_queue(self, queue):
        return queue == "D01_OPERATIONS_REVIEW"

    def is_member(self, employee_id, queue, scope):
        return False


class FakeIncidentService:
    def __init__(self, registry, context_verifier, authorizer):
        self.registry = registry
        self.context_verifier = context_verifier
        self.authorizer = authorizer


class FakeNotificationService:
    def __init__(self, inbox, workforce, context_verifier, authorizer):
        self.inbox = inbox
        self.context_verifier = context_verifier
        self.authorizer = authorizer
        self.role_membership_verifier = FakeQueueMembership(workforce)


class FakeProjector:
    def __init__(self, incident_registry, notification_inbox, workforce):
        context_verifier = FakeContextVerifier()
        authorizer = FakeScopedAuthorizer()
        self.incident_service = FakeIncidentService(incident_registry, context_verifier, authorizer)
        self.notification_service = FakeNotificationService(
            notification_inbox, workforce, context_verifier, authorizer,
        )
        self.severity = IncidentSeverity.HIGH
        self.recipient_role = "D01_OPERATIONS_REVIEW"
        self.clock = lambda: None

    def project(self, *args, **kwargs):
        raise AssertionError("projection runs only when the managed worker executes")


def build_dependencies():
    connection = FakeConnection()
    store = PostgreSQLAgentTaskStore(connection)
    ledger = PostgreSQLModelInvocationLedger.__new__(PostgreSQLModelInvocationLedger)
    ledger._connection = connection
    guard = PostgreSQLModelUsageGuard.__new__(PostgreSQLModelUsageGuard)
    guard.connection = connection
    tool_ledger = PostgreSQLTIAToolInvocationLedger.__new__(PostgreSQLTIAToolInvocationLedger)
    tool_ledger._connection = connection
    provider_guard = PostgreSQLProviderUsageGuard.__new__(PostgreSQLProviderUsageGuard)
    provider_guard._connection = connection
    connection.tool_invocation_ledger = tool_ledger
    connection.provider_usage_guard = provider_guard
    profiles = PostgreSQLAgentCapabilityRepository.__new__(PostgreSQLAgentCapabilityRepository)
    profiles._connection = connection
    workforce = FakeWorkforcePort(connection)
    executor = FakeExecutor(ledger, guard)
    return connection, store, ledger, guard, profiles, workforce, executor


class PostgreSQLRuntimeCompositionTests(unittest.TestCase):
    def _provenance_composition(self, connection, store, resolver):
        return PostgreSQLD03TaskProvenanceComposition(
            task_store=store,
            plan_store=PostgreSQLTaskPayloadProvenancePlanStore(connection),
            classification_resolver=resolver,
        )

    def test_binds_exact_d03_provenance_composition_to_routed_executor(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()

        class Resolver:
            def resolve(self, task): return None
            def resolve_for_execution(self, context): return None

        resolver = Resolver()
        executor.classification_resolver = resolver
        provenance = self._provenance_composition(connection, store, resolver)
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
            task_provenance_composition=provenance,
        )
        self.assertIs(runtime.task_provenance_composition, provenance)
        self.assertIs(runtime.task_provenance_composition.plan_store.connection, connection)
        self.assertIs(executor.classification_resolver, provenance.classification_resolver)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")

    def test_rejects_d03_provenance_resolver_not_used_by_routed_executor(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()

        class Resolver:
            def resolve(self, task): return None
            def resolve_for_execution(self, context): return None

        provenance_resolver = Resolver()
        executor.classification_resolver = Resolver()
        provenance = self._provenance_composition(connection, store, provenance_resolver)
        with self.assertRaisesRegex(ValueError, "exact D03 provenance resolver"):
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
                task_provenance_composition=provenance,
            )

    def test_rejects_d03_provenance_composition_for_another_task_store(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()

        class Resolver:
            def resolve(self, task): return None
            def resolve_for_execution(self, context): return None

        resolver = Resolver()
        executor.classification_resolver = resolver
        other_store = PostgreSQLAgentTaskStore(connection)
        provenance = self._provenance_composition(connection, other_store, resolver)
        with self.assertRaisesRegex(ValueError, "exact runtime task store"):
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
                task_provenance_composition=provenance,
            )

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
        self.assertIsNone(runtime.tool_broker)
        self.assertFalse(runtime.tool_audit_delivery_configured)


    def test_composes_typed_postgres_tool_broker_into_worker_runtime(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        foundation = FakeFoundationAuthorization()
        credentials = FakeCredentials()
        authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=credentials,
        )

        class AuditSink:
            async def record_attempt(self, **event):
                raise AssertionError("audit sink is used only during tool execution")

        class FoundationAppendPort:
            def append(self, envelope, *, transaction_ref=None):
                raise AssertionError("Foundation append occurs only during relay execution")

            def read_exact(self, envelope):
                raise AssertionError("Foundation read-back occurs only during relay execution")

        registry = ToolRegistry((
            ToolSpec("tool.search", "approved_source.search", "SearchRequest", "SearchResult",
                     effect=ToolEffect.READ_ONLY),
        ))
        broker_components = build_postgres_tia_tool_broker(
            connection, registry, {"tool.search": object()},
            capability_authorizer=authorizer,
            audit_sink=AuditSink(),
            foundation_append_port=FoundationAppendPort(),
        )
        runtime = build_postgres_tia_agent_runtime(
            connection, store=store, foundation_authorization=foundation,
            credential_provider=credentials, executor=executor,
            model_invocation_ledger=ledger, model_usage_guard=guard,
            capability_repository=profiles, foundation_workforce_port=workforce,
            foundation_agent_authorizer=authorizer,
            tool_broker_components=broker_components,
        )
        self.assertIs(runtime.tool_broker, broker_components.broker)
        self.assertIs(runtime.tool_broker_components, broker_components)
        self.assertIs(runtime.tool_broker.capability_authorizer, runtime.authorizer)
        self.assertIs(runtime.tool_broker.invocation_ledger, broker_components.invocation_ledger)
        self.assertIs(runtime.tool_broker.typed_audit_relay, broker_components.audit_relay)
        self.assertTrue(runtime.tool_audit_delivery_configured)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")

    def test_rejects_tool_broker_with_different_foundation_authorizer(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        foundation = FakeFoundationAuthorization()
        credentials = FakeCredentials()
        broker_authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=credentials,
        )
        other_authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=credentials,
        )

        class AuditSink:
            async def record_attempt(self, **event): return None

        class FoundationAppendPort:
            def append(self, envelope, *, transaction_ref=None): return None
            def read_exact(self, envelope): return None

        broker_components = build_postgres_tia_tool_broker(
            connection, ToolRegistry((ToolSpec(
                "tool.search", "approved_source.search", "SearchRequest", "SearchResult",
                effect=ToolEffect.READ_ONLY,
            ),)), {"tool.search": object()},
            capability_authorizer=broker_authorizer, audit_sink=AuditSink(),
            foundation_append_port=FoundationAppendPort(),
        )
        with self.assertRaisesRegex(ValueError, "exact runtime Foundation agent authorizer"):
            build_postgres_tia_agent_runtime(
                connection, store=store, foundation_authorization=foundation,
                credential_provider=credentials, executor=executor,
                model_invocation_ledger=ledger, model_usage_guard=guard,
                capability_repository=profiles, foundation_workforce_port=workforce,
                foundation_agent_authorizer=other_authorizer,
                tool_broker_components=broker_components,
            )

    def test_managed_runtime_requires_and_runs_explicit_resource_cleanup(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        runtime = build_postgres_tia_agent_runtime(
            connection, store=store,
            foundation_authorization=FakeFoundationAuthorization(),
            credential_provider=FakeCredentials(), executor=executor,
            model_invocation_ledger=ledger, model_usage_guard=guard,
            capability_repository=profiles, foundation_workforce_port=workforce,
        )
        closed = []
        managed = manage_postgres_tia_agent_runtime(
            runtime, close_resources=lambda: closed.append("released"),
        )
        worker, close = validate_managed_runtime(managed)
        self.assertIs(worker, runtime.worker)
        self.assertTrue(callable(close))
        self.assertEqual(managed.activation_status, "NON_ACTIVATABLE")
        self.assertIs(connection, runtime.store.connection)
        self.assertEqual(closed, [])
        managed.close()
        managed.close()
        self.assertEqual(closed, ["released"])
        self.assertIs(connection, runtime.store.connection)

    def test_managed_runtime_rejects_missing_resource_cleanup(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        runtime = build_postgres_tia_agent_runtime(
            connection, store=store,
            foundation_authorization=FakeFoundationAuthorization(),
            credential_provider=FakeCredentials(), executor=executor,
            model_invocation_ledger=ledger, model_usage_guard=guard,
            capability_repository=profiles, foundation_workforce_port=workforce,
        )
        with self.assertRaisesRegex(TypeError, "explicit caller resource cleanup"):
            manage_postgres_tia_agent_runtime(runtime, close_resources=None)

    def test_composes_postgres_incident_recovery_into_existing_worker_without_activation(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        foundation = FakeFoundationAuthorization()
        credentials = FakeCredentials()
        incident_registry = PostgreSQLIncidentRegistry(connection)
        notification_inbox = PostgreSQLInternalNotificationInbox(connection)
        projector = FakeProjector(incident_registry, notification_inbox, workforce)
        components = build_postgres_tia_incident_projection_components(
            connection, task_store=store, model_invocation_ledger=ledger,
            model_usage_guard=guard, tool_invocation_ledger=connection.tool_invocation_ledger,
            provider_usage_guard=connection.provider_usage_guard,
            foundation_workforce_port=workforce,
            foundation_authorization=foundation, credential_provider=credentials,
            incident_registry=incident_registry, notification_inbox=notification_inbox,
            projector=projector, worker_role_id="tia.agent.orchestrator",
        )
        runtime = build_postgres_tia_agent_runtime(
            connection, store=store, foundation_authorization=foundation,
            credential_provider=credentials, executor=executor,
            model_invocation_ledger=ledger, model_usage_guard=guard,
            capability_repository=profiles, incident_projection_components=components,
        )
        self.assertTrue(runtime.incident_projection_recovery_configured)
        self.assertIs(runtime.worker.incident_projection_recovery_runner, components.runner)
        self.assertIs(runtime.incident_projection_components, components)
        self.assertIs(components.reconciliation_store.connection, connection)
        self.assertIs(components.reconciliation_store.invocation_ledger, components.tool_invocation_ledger)
        self.assertIs(components.reconciliation_store.usage_guard, components.provider_usage_guard)
        self.assertIs(components.tool_invocation_ledger.connection, connection)
        self.assertIs(components.provider_usage_guard.connection, connection)
        self.assertIs(components.incident_registry.connection, connection)
        self.assertIs(components.notification_inbox.connection, connection)
        self.assertIs(components.scope_provider.workforce_port, workforce)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")

    def test_composes_worker_toolbroker_and_incident_recovery_on_one_effect_ledger(self):
        connection, store, model_ledger, model_guard, profiles, workforce, executor = build_dependencies()
        foundation = FakeFoundationAuthorization()
        credentials = FakeCredentials()
        authorizer = FoundationAgentCapabilityAuthorizer(
            foundation, credential_provider=credentials,
        )

        class AuditSink:
            async def record_attempt(self, **event):
                raise AssertionError("audit sink runs only during tool invocation")

        class FoundationAppendPort:
            def append(self, envelope, *, transaction_ref=None):
                raise AssertionError("Foundation append runs only during relay execution")

            def read_exact(self, envelope):
                raise AssertionError("Foundation read-back runs only during relay execution")

        broker_components = build_postgres_tia_tool_broker(
            connection,
            ToolRegistry((ToolSpec(
                "tool.search", "approved_source.search", "SearchRequest", "SearchResult",
                effect=ToolEffect.READ_ONLY,
            ),)),
            {"tool.search": object()},
            capability_authorizer=authorizer,
            audit_sink=AuditSink(),
            foundation_append_port=FoundationAppendPort(),
        )
        incident_registry = PostgreSQLIncidentRegistry(connection)
        notification_inbox = PostgreSQLInternalNotificationInbox(connection)
        projector = FakeProjector(incident_registry, notification_inbox, workforce)
        incident_components = build_postgres_tia_incident_projection_components(
            connection,
            task_store=store,
            model_invocation_ledger=model_ledger,
            model_usage_guard=model_guard,
            tool_invocation_ledger=broker_components.invocation_ledger,
            provider_usage_guard=connection.provider_usage_guard,
            foundation_workforce_port=workforce,
            foundation_authorization=foundation,
            credential_provider=credentials,
            incident_registry=incident_registry,
            notification_inbox=notification_inbox,
            projector=projector,
            worker_role_id="tia.agent.orchestrator",
        )
        runtime = build_postgres_tia_agent_runtime(
            connection,
            store=store,
            foundation_authorization=foundation,
            credential_provider=credentials,
            executor=executor,
            model_invocation_ledger=model_ledger,
            model_usage_guard=model_guard,
            capability_repository=profiles,
            foundation_workforce_port=workforce,
            foundation_agent_authorizer=authorizer,
            tool_broker_components=broker_components,
            incident_projection_components=incident_components,
        )
        self.assertIs(runtime.worker.store, store)
        self.assertIs(runtime.worker.incident_projection_recovery_runner, incident_components.runner)
        self.assertIs(runtime.tool_broker, broker_components.broker)
        self.assertIs(incident_components.tool_invocation_ledger, broker_components.invocation_ledger)
        self.assertIs(incident_components.reconciliation_store.invocation_ledger,
                      broker_components.invocation_ledger)
        self.assertIs(runtime.tool_broker.capability_authorizer, runtime.authorizer)
        self.assertEqual(runtime.activation_status, "NON_ACTIVATABLE")

    def test_rejects_model_usage_guard_for_provider_reconciliation(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        incident_registry = PostgreSQLIncidentRegistry(connection)
        notification_inbox = PostgreSQLInternalNotificationInbox(connection)
        projector = FakeProjector(incident_registry, notification_inbox, workforce)
        with self.assertRaisesRegex(TypeError, "PostgreSQL provider usage guard"):
            build_postgres_tia_incident_projection_components(
                connection, task_store=store, model_invocation_ledger=ledger,
                model_usage_guard=guard, tool_invocation_ledger=connection.tool_invocation_ledger,
                provider_usage_guard=guard, foundation_workforce_port=workforce,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(), incident_registry=incident_registry,
                notification_inbox=notification_inbox, projector=projector,
                worker_role_id="tia.agent.orchestrator",
            )

    def test_rejects_unmapped_human_recipient_queue(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        incident_registry = PostgreSQLIncidentRegistry(connection)
        notification_inbox = PostgreSQLInternalNotificationInbox(connection)
        projector = FakeProjector(incident_registry, notification_inbox, workforce)
        projector.recipient_role = "D01_UNMAPPED_REVIEW"
        with self.assertRaisesRegex(ValueError, "explicit configured Foundation queue mapping"):
            build_postgres_tia_incident_projection_components(
                connection, task_store=store, model_invocation_ledger=ledger,
                model_usage_guard=guard, tool_invocation_ledger=connection.tool_invocation_ledger,
                provider_usage_guard=connection.provider_usage_guard,
                foundation_workforce_port=workforce,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(), incident_registry=incident_registry,
                notification_inbox=notification_inbox, projector=projector,
                worker_role_id="tia.agent.orchestrator",
            )

    def test_rejects_projection_store_on_a_split_postgres_connection(self):
        connection, store, ledger, guard, profiles, workforce, executor = build_dependencies()
        other = FakeConnection()
        with self.assertRaisesRegex(ValueError, "notification inbox must use the exact"):
            build_postgres_tia_incident_projection_components(
                connection, task_store=store, model_invocation_ledger=ledger,
                model_usage_guard=guard, tool_invocation_ledger=connection.tool_invocation_ledger,
                provider_usage_guard=connection.provider_usage_guard,
                foundation_workforce_port=workforce,
                foundation_authorization=FakeFoundationAuthorization(),
                credential_provider=FakeCredentials(),
                incident_registry=PostgreSQLIncidentRegistry(connection),
                notification_inbox=PostgreSQLInternalNotificationInbox(other),
                projector=FakeProjector(PostgreSQLIncidentRegistry(connection), PostgreSQLInternalNotificationInbox(other), workforce),
                worker_role_id="tia.agent.orchestrator",
            )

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
        repository.read_exact = None

        with self.assertRaisesRegex(ValueError, "exact primary read-back"):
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
