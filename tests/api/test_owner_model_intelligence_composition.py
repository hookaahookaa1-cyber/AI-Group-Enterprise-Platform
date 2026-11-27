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

    def _trusted_employee_id(self, context):
        return context.principal.employee_id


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
