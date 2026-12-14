from types import SimpleNamespace

import pytest

from ai_group_api.owner_model_intelligence import (
    FoundationSessionRequestGuard,
    _validate_owner_employee,
)


class FakeFoundation:
    def __init__(self):
        self.access = SimpleNamespace(owner_id="principal-owner")
        self.repository = SimpleNamespace(identities={
            "owner": SimpleNamespace(
                identity_id="principal-owner",
                employee_id="employee-owner",
                status=SimpleNamespace(value="active"),
            )
        })
        self.resumed = []

    def resume_session(self, session_id):
        self.resumed.append(session_id)
        return SimpleNamespace(principal=SimpleNamespace(employee_id="employee-owner"))


def test_owner_employee_must_be_explicitly_linked_to_enrolled_active_principal():
    foundation = FakeFoundation()
    _validate_owner_employee(foundation, "employee-owner")
    with pytest.raises(ValueError):
        _validate_owner_employee(foundation, "principal-owner")
    with pytest.raises(ValueError):
        _validate_owner_employee(foundation, "")


def test_guard_requires_cookie_and_revalidates_foundation_session():
    foundation = FakeFoundation()
    guard = FoundationSessionRequestGuard(foundation)
    request = SimpleNamespace(cookies={})
    with pytest.raises(PermissionError):
        with guard.bind(request):
            pass

    request.cookies["__Host-ai_group_session"] = "a" * 32
    with guard.bind(request) as context:
        assert context.principal.employee_id == "employee-owner"
    assert foundation.resumed == ["a" * 32]


def test_real_foundation_session_guard_accepts_active_owner_and_rejects_revoked_session():
    import time

    from group_foundation.application import FoundationApplication
    from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
    from group_foundation.sqlite_repository import SQLiteRegistryRepository
    from group_foundation.trusted_identity import (
        AuthenticationError,
        ExternalIdentityBinding,
        VerifiedIdentityClaims,
    )
    from ai_group_api.google_auth import SESSION_COOKIE_NAME

    issuer = "https://identity.example.test"
    subject = "owner-subject"

    class Verifier:
        def verify(self, credential):
            assert credential == "test-credential"
            now = int(time.time())
            return VerifiedIdentityClaims(
                issuer, subject, "ai-group-api", now - 5, now + 3600, now - 1
            )

    repository = SQLiteRegistryRepository(":memory:")
    try:
        repository.add_employee(Employee("EMP-OWNER", "Owner"))
        repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE
        ))
        foundation = FoundationApplication(
            repository,
            credential_verifier=Verifier(),
            expected_issuer=issuer,
            expected_audience="ai-group-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            issuer, subject, "OWNER", "EMP-OWNER"
        ))
        authenticated = foundation.authenticate("test-credential")
        _validate_owner_employee(foundation, "EMP-OWNER")

        guard = FoundationSessionRequestGuard(foundation)
        request = SimpleNamespace(cookies={
            SESSION_COOKIE_NAME: authenticated.session_id
        })
        with guard.bind(request) as context:
            assert context.principal.principal_id == "OWNER"
            assert context.principal.employee_id == "EMP-OWNER"

        foundation.revoke_current_session_as(authenticated, reason="integration test")
        with pytest.raises(AuthenticationError):
            with guard.bind(request):
                pass
    finally:
        repository.close()


def test_composed_owner_model_intelligence_app_enforces_identity_and_csrf():
    import time

    from fastapi.testclient import TestClient

    from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
    from ai_group_api.owner_model_intelligence import create_owner_model_intelligence_app
    from ai_group_platform.contracts import EventContractRegistry
    from ai_group_platform.runtime import PlatformRuntime
    from group_foundation.application import FoundationApplication
    from group_foundation.models import Employee, IdentityStatus, PrincipalIdentity
    from group_foundation.sqlite_repository import SQLiteRegistryRepository
    from group_foundation.trusted_identity import (
        ExternalIdentityBinding,
        VerifiedIdentityClaims,
    )

    issuer = "https://identity.example.test"
    claims_by_credential = {
        "owner-token": ("owner-subject", "OWNER", "EMP-OWNER"),
        "staff-token": ("staff-subject", "PRINCIPAL-STAFF", "EMP-STAFF"),
    }

    class Verifier:
        def verify(self, credential):
            subject, principal_id, employee_id = claims_by_credential[credential]
            now = int(time.time())
            return VerifiedIdentityClaims(
                issuer, subject, "ai-group-api", now - 5, now + 3600, now - 1
            )

    repository = SQLiteRegistryRepository(":memory:")
    try:
        repository.add_employee(Employee("EMP-OWNER", "Owner"))
        repository.add_employee(Employee("EMP-STAFF", "Staff"))
        repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE
        ))
        repository.add_identity(PrincipalIdentity(
            "PRINCIPAL-STAFF", "EMP-STAFF", status=IdentityStatus.ACTIVE
        ))
        foundation = FoundationApplication(
            repository,
            credential_verifier=Verifier(),
            expected_issuer=issuer,
            expected_audience="ai-group-api",
        )
        foundation.identity_bindings.add(ExternalIdentityBinding(
            issuer, "owner-subject", "OWNER", "EMP-OWNER"
        ))
        foundation.identity_bindings.add(ExternalIdentityBinding(
            issuer, "staff-subject", "PRINCIPAL-STAFF", "EMP-STAFF"
        ))
        runtime = PlatformRuntime.with_foundation(
            repository.connection,
            consumer_name="owner-model-intelligence-integration",
            contracts=EventContractRegistry(),
            handlers={},
            foundation_application=foundation,
        )
        app = create_owner_model_intelligence_app(
            runtime, foundation, owner_employee_id="EMP-OWNER"
        )
        owner_session = foundation.authenticate("owner-token")
        staff_session = foundation.authenticate("staff-token")

        payload = {
            "expected_version": 0,
            "change_reason": "composed application integration test",
            "targets": [{
                "target_id": "local-test",
                "provider_id": "local",
                "model_id": "synthetic-model",
                "tier": "local",
                "allowed_classifications": ["public"],
                "enabled": True,
                "provider_account_id": "test-account",
                "provider_project_id": "test-project",
                "quota_scope_id": "test-project",
                "api_surface": "test.generate",
                "secret_reference_id": "secret://group/test/model",
            }],
            "routes": [{
                "workload_id": "integration-test",
                "primary_target_id": "local-test",
                "fallback_target_ids": [],
            }],
        }
        with TestClient(app, base_url="https://testserver") as client:
            assert client.get("/api/v1/ai/model-candidates").status_code == 401

            owner_response = client.get(
                "/api/v1/ai/model-candidates",
                cookies={SESSION_COOKIE_NAME: owner_session.session_id},
            )
            assert owner_response.status_code == 200
            assert owner_response.json() == {"items": []}

            staff_response = client.get(
                "/api/v1/ai/model-candidates",
                cookies={SESSION_COOKIE_NAME: staff_session.session_id},
            )
            assert staff_response.status_code == 403

            csrf_missing = client.put(
                "/api/v1/ai/model-configurations/integration",
                json=payload,
                cookies={SESSION_COOKIE_NAME: owner_session.session_id},
            )
            assert csrf_missing.status_code == 403

            csrf_valid = client.put(
                "/api/v1/ai/model-configurations/integration",
                json=payload,
                cookies={
                    SESSION_COOKIE_NAME: owner_session.session_id,
                    CSRF_COOKIE_NAME: owner_session.csrf_token,
                },
                headers={"x-csrf-token": owner_session.csrf_token},
            )
            assert csrf_valid.status_code == 200
            assert csrf_valid.json()["version"] == 1
            config_response = client.get(
                "/api/v1/ai/model-configurations/integration",
                cookies={SESSION_COOKIE_NAME: owner_session.session_id},
            )
            assert config_response.status_code == 200
            configured_target = config_response.json()["targets"][0]
            assert configured_target["provider_account_id"] == "test-account"
            assert configured_target["provider_project_id"] == "test-project"
            assert configured_target["quota_scope_id"] == "test-project"
            assert configured_target["api_surface"] == "test.generate"
            assert configured_target["secret_reference_id"] == "secret://group/test/model"

            foundation.revoke_current_session_as(
                owner_session, reason="integration test revocation"
            )
            revoked_response = client.get(
                "/api/v1/ai/model-candidates",
                cookies={SESSION_COOKIE_NAME: owner_session.session_id},
            )
            assert revoked_response.status_code == 401
    finally:
        repository.close()
