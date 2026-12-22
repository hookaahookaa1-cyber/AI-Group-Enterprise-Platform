import asyncio
import time
import unittest
import sqlite3
import tempfile
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from group_foundation.application import FoundationApplication
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PermissionDefinition, PermissionStatus,
    PrincipalIdentity, RolePermissionGrant, Scope,
)
from group_foundation.repository import InMemoryRegistryRepository, ScopedPermissionGrant
from group_foundation.trusted_identity import (
    ExternalIdentityBinding, VerifiedIdentityClaims, SQLiteWorkloadCredentialReplayStore,
)
from tia.agents.catalog import TIA_ROLE_CATALOG
from tia.agents.contracts import AgentTaskEnvelope
from tia.agents.execution import AgentExecutionDenied
from tia.agents.contracts import AgentTaskResult, AgentTaskStatus
from tia.agents.recovery import AgentEffectClass, AgentExecutionPolicy
from tia.agents.foundation_authorizer import (
    FoundationAgentCapabilityAuthorizer, FoundationModelUsageActorResolver,
)
from tia.agents.audit_sink import FoundationRegistryToolAuditSink
from tia.agents.invocation_ledger import SQLiteTIAToolInvocationLedger
from tia.agents.task_store import SQLiteAgentTaskStore
from tia.agents.worker import TIAAgentTaskWorker
from tia.agents.tool_broker import ToolBroker, ToolCallResult, ToolEffect, ToolRegistry, ToolSpec


ISSUER = "https://workload.example"
AUDIENCE = "tia-agent-runtime"
EMPLOYEE = "EMP-ORCHESTRATOR"
PRINCIPAL = "PRINCIPAL-ORCHESTRATOR"
ROLE_ID = "tia.agent.orchestrator"
CAPABILITY = "task.route"
SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")


class StubVerifier:
    def __init__(self, credential_id="credential-1", *, lifetime=120):
        now = int(time.time())
        self.claims = VerifiedIdentityClaims(
            ISSUER, "workload-subject-orchestrator", AUDIENCE,
            now - 5, now + lifetime, now - 5,
            credential_id=credential_id,
        )

    def verify(self, credential):
        if credential != "signed-workload-credential":
            raise ValueError("invalid signature")
        return self.claims


class StubCredentialProvider:
    def __init__(self, credential="signed-workload-credential"):
        self.credential = credential

    def get_credential(self, role_id):
        if role_id != ROLE_ID:
            raise ValueError("unknown workload role")
        return self.credential


class WorkerCredentialProvider:
    def __init__(self, base):
        self.base = base

    def get_credential(self, role_id):
        return self.base.get_credential(role_id)

    def get_credential_for_worker(self, worker_id, role_id):
        if worker_id not in (EMPLOYEE, "EMPLOYEE-OTHER"):
            raise ValueError("unknown worker identity")
        return self.base.get_credential(role_id)


class RotatingVerifier:
    def verify(self, credential):
        if not credential.startswith("signed-workload-"):
            raise ValueError("invalid signature")
        now = int(time.time())
        return VerifiedIdentityClaims(
            ISSUER, "workload-subject-orchestrator", AUDIENCE,
            now - 5, now + 120, now - 5, credential_id=credential,
        )


class RotatingCredentialProvider:
    def __init__(self):
        self.calls = 0

    def get_credential(self, role_id):
        if role_id != ROLE_ID:
            raise ValueError("unknown workload role")
        self.calls += 1
        return f"signed-workload-{self.calls}"


def build_fixture(*, grant=True, identity_type="virtual_agent", assignment_role=ROLE_ID, rotating=False):
    repo = InMemoryRegistryRepository()
    repo.add_group(Group("GROUP-1", "Group"))
    repo.add_company(Company("COMPANY-1", "GROUP-1", "Company"))
    repo.add_business(Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "TIA"))
    repo.add_employee(Employee(EMPLOYEE, "TIA Orchestrator", workforce_type="virtual"))
    repo.add_role(JobRole(ROLE_ID, "TIA Operations Coordinator", None))
    repo.add_identity(PrincipalIdentity(
        PRINCIPAL, EMPLOYEE, principal_type=identity_type, status=IdentityStatus.ACTIVE,
    ))
    repo.add_assignment(Assignment(
        "ASSIGNMENT-1", EMPLOYEE, assignment_role, SCOPE, AssignmentStatus.ASSIGNED,
    ))
    repo.add_permission_definition(PermissionDefinition(
        CAPABILITY, "Route approved TIA tasks", False, PermissionStatus.ACTIVE, "OWNER",
    ))
    repo.add_role_permission(RolePermissionGrant(
        "ROLE-PERMISSION-1", ROLE_ID, CAPABILITY, SCOPE, "OWNER", True,
    ))
    if grant:
        repo.add_scoped_grant(ScopedPermissionGrant(
            "SCOPED-GRANT-1", EMPLOYEE, CAPABILITY, SCOPE, "OWNER", True,
        ))
    credential_verifier = RotatingVerifier() if rotating else StubVerifier()
    app = FoundationApplication(
        repo,
        workload_credential_verifier=credential_verifier,
        workload_expected_issuer=ISSUER,
        workload_expected_audience=AUDIENCE,
    )
    app.identity_bindings.add(ExternalIdentityBinding(
        ISSUER, "workload-subject-orchestrator", PRINCIPAL, EMPLOYEE,
    ))
    role = TIA_ROLE_CATALOG.get_role(ROLE_ID)
    task = AgentTaskEnvelope(
        task_id="TASK-1", role_id=ROLE_ID, scope=SCOPE,
        correlation_id="CORR-1", request_id="REQUEST-1",
        input_contract=role.input_contracts[0], input_payload={"request": "sample"},
        expected_output_contract=role.output_contracts[0],
        idempotency_key="IDEMPOTENCY-1",
        created_at=datetime.now(timezone.utc),
        deadline_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        requested_capabilities=(CAPABILITY,),
    )
    provider = RotatingCredentialProvider() if rotating else StubCredentialProvider()
    authorizer = FoundationAgentCapabilityAuthorizer(
        app, credential_provider=provider,
    )
    return app, task, role, authorizer


class FoundationAgentAuthorizerTests(unittest.TestCase):
    def test_agent_authorizer_accepts_provider_neutral_workload_authorization_port(self):
        _, task, role, base_authorizer = build_fixture()
        context = SimpleNamespace(
            principal=SimpleNamespace(employee_id=EMPLOYEE),
            session_id="temporary-session",
        )

        class AuthorizationPort:
            def __init__(self):
                self.calls = []

            def authenticate_virtual_agent(self, credential, *, role_id, scope):
                self.calls.append(("authenticate", credential, role_id, scope))
                return context

            def check_scope_access_as(self, trusted_context, *, permission, scope):
                self.calls.append(("authorize", trusted_context, permission, scope))

            def revoke_current_session_as(self, trusted_context, *, reason):
                self.calls.append(("revoke", trusted_context, reason))

        port = AuthorizationPort()
        authorizer = FoundationAgentCapabilityAuthorizer(
            port, credential_provider=base_authorizer.credential_provider,
        )
        granted = asyncio.run(authorizer.authorize(task, role))
        self.assertEqual(granted, frozenset({CAPABILITY}))
        self.assertEqual(
            [item[0] for item in port.calls],
            ["authenticate", "authorize", "revoke"],
        )
        self.assertEqual(port.calls[0][2:], (ROLE_ID, SCOPE))
        self.assertEqual(port.calls[1][2:], (CAPABILITY, SCOPE))
        self.assertEqual(port.calls[2][2], "workload_authorization_complete")

    def test_agent_authorizer_rejects_incomplete_foundation_workload_port(self):
        _, _, _, base_authorizer = build_fixture()
        with self.assertRaisesRegex(TypeError, "authorization port is incomplete"):
            FoundationAgentCapabilityAuthorizer(
                SimpleNamespace(authenticate_virtual_agent=lambda *args, **kwargs: None),
                credential_provider=base_authorizer.credential_provider,
            )

    def test_model_usage_actor_resolver_returns_authenticated_employee_and_closes_session(self):
        app, task, role, authorizer = build_fixture()
        resolver = FoundationModelUsageActorResolver(
            app, credential_provider=authorizer.credential_provider,
        )
        actor_id = resolver.resolve_actor_id(actor_role_id=ROLE_ID, scope=SCOPE)
        self.assertEqual(actor_id, EMPLOYEE)
        sessions = app.sessions.list_for_employee(EMPLOYEE)
        self.assertEqual(len(sessions), 1)
        self.assertFalse(sessions[0].active)

    def test_model_usage_actor_resolver_requires_exact_worker_credential_identity(self):
        app, task, role, authorizer = build_fixture()
        provider = WorkerCredentialProvider(authorizer.credential_provider)
        resolver = FoundationModelUsageActorResolver(app, credential_provider=provider)
        self.assertEqual(
            resolver.resolve_actor_id_for_worker(
                worker_id=EMPLOYEE, actor_role_id=ROLE_ID, scope=SCOPE,
            ),
            EMPLOYEE,
        )
        with self.assertRaises(AgentExecutionDenied):
            resolver.resolve_actor_id_for_worker(
                worker_id="EMPLOYEE-OTHER", actor_role_id=ROLE_ID, scope=SCOPE,
            )

    def test_model_usage_actor_resolver_rejects_wrong_role_or_scope(self):
        app, task, role, authorizer = build_fixture()
        resolver = FoundationModelUsageActorResolver(
            app, credential_provider=authorizer.credential_provider,
        )
        with self.assertRaises(AgentExecutionDenied):
            resolver.resolve_actor_id(actor_role_id="tia.agent.discovery", scope=SCOPE)
        with self.assertRaises(AgentExecutionDenied):
            resolver.resolve_actor_id(
                actor_role_id=ROLE_ID,
                scope=Scope("GROUP-OTHER", "COMPANY-OTHER", "BUSINESS-OTHER"),
            )

    def test_active_virtual_agent_receives_only_foundation_approved_capabilities(self):
        _, task, role, authorizer = build_fixture()
        granted = asyncio.run(authorizer.authorize(task, role))
        self.assertEqual(granted, frozenset({CAPABILITY}))
        sessions = authorizer.foundation.sessions.list_for_employee(EMPLOYEE)
        self.assertEqual(len(sessions), 1)
        self.assertFalse(sessions[0].active)

    def test_policy_bound_task_requires_worker_specific_foundation_identity(self):
        from tia.agents.execution import AgentExecutionContext
        app, task, role, authorizer = build_fixture(rotating=True)
        authorizer.credential_provider = WorkerCredentialProvider(authorizer.credential_provider)
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id=EMPLOYEE,
            allowed_alternate_worker_ids=("EMPLOYEE-OTHER",),
            allowed_role_ids=(ROLE_ID,), effect_class=AgentEffectClass.READ_ONLY,
        )
        policy_task = replace(task, execution_policy=policy)
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize(policy_task, role))
        granted = asyncio.run(authorizer.authorize_for_worker(policy_task, role, EMPLOYEE))
        self.assertEqual(granted, frozenset({CAPABILITY}))
        context = AgentExecutionContext(
            policy_task, role, frozenset({CAPABILITY}), worker_id=EMPLOYEE,
            attempt_id="attempt-1",
        )
        asyncio.run(authorizer.authorize_tool(context, CAPABILITY))
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize_for_worker(policy_task, role, "EMPLOYEE-OTHER"))
        sessions = app.sessions.list_for_employee(EMPLOYEE)
        self.assertTrue(all(not session.active for session in sessions))

        _, unconfigured_task, unconfigured_role, unconfigured_authorizer = build_fixture()
        unconfigured_policy_task = replace(unconfigured_task, execution_policy=policy)
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(unconfigured_authorizer.authorize_for_worker(
                unconfigured_policy_task, unconfigured_role, EMPLOYEE,
            ))

    def test_worker_authorization_does_not_fabricate_missing_typed_provenance(self):
        _, task, role, base_authorizer = build_fixture()
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id=EMPLOYEE,
            allowed_alternate_worker_ids=(), allowed_role_ids=(ROLE_ID,),
            effect_class=AgentEffectClass.READ_ONLY,
        )
        policy_task = replace(task, execution_policy=policy)
        context = SimpleNamespace(
            principal=SimpleNamespace(employee_id=EMPLOYEE),
            session_id="temporary-session",
        )

        class AuthorizationPort:
            def __init__(self):
                self.revoked = False

            def authenticate_virtual_agent(self, credential, *, role_id, scope):
                return context

            def check_scope_access_as(self, trusted_context, *, permission, scope):
                return None

            def revoke_current_session_as(self, trusted_context, *, reason):
                self.revoked = True

        port = AuthorizationPort()
        authorizer = FoundationAgentCapabilityAuthorizer(
            port, credential_provider=WorkerCredentialProvider(base_authorizer.credential_provider),
        )
        result = asyncio.run(authorizer.authorize_for_worker_with_provenance(
            policy_task, role, EMPLOYEE,
        ))
        self.assertEqual(result.capabilities, frozenset(policy_task.requested_capabilities))
        self.assertIsNone(result.actor_provenance)
        self.assertTrue(port.revoked)

    def test_missing_individual_scoped_grant_is_denied(self):
        _, task, role, authorizer = build_fixture(grant=False)
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize(task, role))

    def test_human_identity_cannot_authenticate_as_virtual_agent(self):
        _, task, role, authorizer = build_fixture(identity_type="human")
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize(task, role))

    def test_agent_must_have_the_exact_active_role_assignment(self):
        _, task, role, authorizer = build_fixture(assignment_role="tia.agent.discovery")
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize(task, role))


    def test_tool_authorization_uses_fresh_identity_and_observes_revoked_grant(self):
        from tia.agents.execution import AgentExecutionContext
        _, task, role, authorizer = build_fixture(rotating=True)
        asyncio.run(authorizer.authorize(task, role))
        context = AgentExecutionContext(task, role, frozenset({CAPABILITY}))
        authorizer.foundation.repository.revoke_scoped_grant("SCOPED-GRANT-1")
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize_tool(context, CAPABILITY))
        self.assertEqual(authorizer.credential_provider.calls, 2)

    def test_workload_credential_cannot_be_replayed(self):
        _, task, role, authorizer = build_fixture()
        asyncio.run(authorizer.authorize(task, role))
        with self.assertRaises(AgentExecutionDenied):
            asyncio.run(authorizer.authorize(task, role))

    def test_workload_credential_lifetime_is_bounded(self):
        from group_foundation.trusted_identity import (
            InMemoryIdentityBindingStore, InMemoryWorkloadCredentialReplayStore,
            WorkloadIdentityBoundary, AuthenticationError,
        )
        bindings = InMemoryIdentityBindingStore()
        bindings.add(ExternalIdentityBinding(
            ISSUER, "subject", PRINCIPAL, EMPLOYEE,
        ))
        verifier = StubVerifier(lifetime=901)
        boundary = WorkloadIdentityBoundary(
            verifier, bindings, replay_store=InMemoryWorkloadCredentialReplayStore(),
            expected_issuer=ISSUER, expected_audience=AUDIENCE,
            max_lifetime_seconds=900,
        )
        with self.assertRaises(AuthenticationError):
            boundary.authenticate("signed-workload-credential")

    def test_sqlite_replay_guard_rejects_repeated_credential_id(self):
        db = sqlite3.connect(":memory:")
        try:
            replay = SQLiteWorkloadCredentialReplayStore(db)
            self.assertTrue(replay.consume(ISSUER, "subject", "jti-1", int(time.time()) + 60))
            self.assertFalse(replay.consume(ISSUER, "subject", "jti-1", int(time.time()) + 60))
        finally:
            db.close()


    def test_sqlite_replay_guard_survives_connection_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/workload-replay.sqlite3"
            first = sqlite3.connect(path, timeout=10)
            try:
                replay = SQLiteWorkloadCredentialReplayStore(first)
                self.assertTrue(
                    replay.consume(ISSUER, "subject", "restart-jti", int(time.time()) + 120)
                )
            finally:
                first.close()

            second = sqlite3.connect(path, timeout=10)
            try:
                replay = SQLiteWorkloadCredentialReplayStore(second)
                self.assertFalse(
                    replay.consume(ISSUER, "subject", "restart-jti", int(time.time()) + 120)
                )
            finally:
                second.close()

    def test_sqlite_replay_guard_allows_only_one_concurrent_consumer_across_connections(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/workload-replay-race.sqlite3"
            setup = sqlite3.connect(path, timeout=10)
            SQLiteWorkloadCredentialReplayStore(setup)
            setup.close()
            expires_at = int(time.time()) + 120

            def consume(_):
                connection = sqlite3.connect(path, timeout=10)
                try:
                    replay = SQLiteWorkloadCredentialReplayStore(connection)
                    return replay.consume(ISSUER, "subject", "concurrent-jti", expires_at)
                finally:
                    connection.close()

            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(consume, range(16)))

            self.assertEqual(results.count(True), 1)
            self.assertEqual(results.count(False), 15)
            reader = sqlite3.connect(path, timeout=10)
            try:
                count = reader.execute(
                    """SELECT COUNT(*) FROM workload_credential_replays
                       WHERE issuer=? AND subject=? AND credential_id=?""",
                    (ISSUER, "subject", "concurrent-jti"),
                ).fetchone()[0]
                self.assertEqual(count, 1)
            finally:
                reader.close()


    def test_sqlite_replay_guard_refuses_to_commit_caller_owned_transaction(self):
        db = sqlite3.connect(":memory:")
        try:
            replay = SQLiteWorkloadCredentialReplayStore(db)
            db.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
            db.execute("INSERT INTO caller_work(value) VALUES ('pending')")
            self.assertTrue(db.in_transaction)

            with self.assertRaisesRegex(RuntimeError, "requires an idle connection"):
                replay.consume(ISSUER, "subject", "transaction-jti", int(time.time()) + 60)

            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0], 1)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM workload_credential_replays").fetchone()[0],
                0,
            )
            db.rollback()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0], 0)
        finally:
            db.close()


    def test_sqlite_replay_store_schema_setup_does_not_commit_caller_transaction(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE caller_work (value TEXT NOT NULL)")
            db.execute("INSERT INTO caller_work(value) VALUES ('pending')")
            self.assertTrue(db.in_transaction)

            SQLiteWorkloadCredentialReplayStore(db)

            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0], 1)
            db.rollback()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM caller_work").fetchone()[0], 0)
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='workload_credential_replays'"
                ).fetchone()[0],
                0,
            )

            # A later idle initialization recreates the rolled-back schema.
            SQLiteWorkloadCredentialReplayStore(db)
            self.assertEqual(
                db.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='workload_credential_replays'"
                ).fetchone()[0],
                1,
            )
        finally:
            db.close()


    def test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor(self):
        app, task, role, base_authorizer = build_fixture(rotating=True)
        provider = WorkerCredentialProvider(base_authorizer.credential_provider)
        authorizer = FoundationAgentCapabilityAuthorizer(app, credential_provider=provider)
        policy = AgentExecutionPolicy(
            policy_version="v1", primary_worker_id=EMPLOYEE,
            allowed_alternate_worker_ids=("EMPLOYEE-OTHER",),
            allowed_role_ids=(ROLE_ID,), effect_class=AgentEffectClass.READ_ONLY,
        )
        policy_task = replace(task, execution_policy=policy)

        db = sqlite3.connect(":memory:")
        store = SQLiteAgentTaskStore(db)
        ledger = SQLiteTIAToolInvocationLedger(db)
        tool_id = "tia.test.policy-bound-audit"
        output_contract = role.output_contracts[0]
        spec = ToolSpec(
            tool_id, CAPABILITY, role.input_contracts[0], output_contract,
            effect=ToolEffect.READ_ONLY,
        )

        class Adapter:
            def __init__(self):
                self.actor_ids = []
                self.scopes = []

            async def invoke(self, payload, *, scope, correlation_id, idempotency_key, actor_id, task_id):
                self.actor_ids.append(actor_id)
                self.scopes.append((scope, correlation_id, task_id))
                return ToolCallResult(
                    tool_id=tool_id, output_contract=output_contract,
                    payload={"accepted": True},
                )

        adapter = Adapter()
        sink = FoundationRegistryToolAuditSink(app.repository)
        broker = ToolBroker(
            ToolRegistry((spec,)), {tool_id: adapter},
            capability_authorizer=authorizer, audit_sink=sink,
            invocation_ledger=ledger,
        )

        class Executor:
            async def run(self, context):
                self.context = context
                await broker.invoke(
                    context, tool_id, {"request": "bounded-test"},
                    idempotency_key="fnd061-policy-bound-invocation-1",
                )
                now = datetime.now(timezone.utc)
                return AgentTaskResult(
                    task_id=context.task.task_id, role_id=context.role.role_id,
                    scope=context.task.scope, correlation_id=context.task.correlation_id,
                    status=AgentTaskStatus.SUCCEEDED,
                    output_contract=context.role.output_contracts[0],
                    output_payload={"completed": True}, evidence_ids=(), warnings=(),
                    started_at=now, finished_at=now,
                )

        executor = Executor()
        now = datetime.now(timezone.utc)
        store.enqueue(policy_task, now=now)
        worker = TIAAgentTaskWorker(store, authorizer=authorizer, executor=executor)
        try:
            run = asyncio.run(worker.run_once(worker_id=EMPLOYEE, now=now))

            self.assertEqual((run.claimed, run.succeeded), (1, 1))
            self.assertTrue(executor.context.worker_identity_verified)
            self.assertEqual(executor.context.worker_id, EMPLOYEE)
            self.assertTrue(executor.context.attempt_id)
            actor_provenance = executor.context.actor_provenance
            self.assertIsNotNone(actor_provenance)
            self.assertEqual(actor_provenance.principal_id, PRINCIPAL)
            self.assertEqual(actor_provenance.principal_type, "virtual_agent")
            self.assertEqual(actor_provenance.employee_id, EMPLOYEE)
            self.assertEqual(actor_provenance.worker_id, EMPLOYEE)
            self.assertEqual(actor_provenance.role_id, ROLE_ID)
            self.assertEqual(actor_provenance.scope, SCOPE)
            self.assertIsNotNone(actor_provenance.authenticated_at.tzinfo)
            stored = store.get(policy_task.task_id)
            self.assertEqual(stored.selected_worker_id, EMPLOYEE)
            self.assertEqual(stored.last_attempt_id, executor.context.attempt_id)
            self.assertEqual(adapter.actor_ids, [ROLE_ID])
            self.assertEqual(adapter.scopes, [(SCOPE, "CORR-1", "TASK-1")])

            events = app.repository.list_audit_events(
                correlation_id="CORR-1", resource_type="tia_tool_invocation",
                resource_id="TASK-1",
            )
            self.assertEqual(sorted(event.outcome for event in events), ["completed", "started"])
            self.assertTrue(all(event.actor_id == EMPLOYEE for event in events))
            self.assertTrue(all(event.action == "tia.tool.invoke" for event in events))
            self.assertTrue(all(event.scope_key == "business:BUSINESS-1" for event in events))
            self.assertTrue(all(
                f"attempt_id={executor.context.attempt_id}" in event.reason
                for event in events
            ))
            self.assertTrue(all("raw-secret-or-payload" not in event.reason for event in events))
            sessions = app.sessions.list_for_employee(EMPLOYEE)
            self.assertTrue(sessions)
            self.assertTrue(all(not session.active for session in sessions))
        finally:
            db.close()



if __name__ == "__main__":
    unittest.main()
