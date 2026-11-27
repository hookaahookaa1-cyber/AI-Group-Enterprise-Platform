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
