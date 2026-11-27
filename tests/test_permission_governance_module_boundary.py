"""Permission governance module boundary tests."""

def test_access_controller_composes_permission_governance():
    from group_foundation.access_control import AccessController
    from group_foundation.permission_governance import PermissionGovernanceMixin

    assert issubclass(AccessController, PermissionGovernanceMixin)
    assert callable(AccessController.create_permission_definition)
    assert callable(AccessController.create_authority_rule)
