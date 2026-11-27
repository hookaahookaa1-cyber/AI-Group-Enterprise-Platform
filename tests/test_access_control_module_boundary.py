"""Compatibility tests for the extracted access-control module."""

def test_legacy_service_import_reexports_access_controller():
    from group_foundation.services import AccessController as legacy
    from group_foundation.access_control import AccessController as extracted

    assert legacy is extracted


def test_owner_reserved_action_catalogue_remains_compatible():
    from group_foundation.services import OWNER_RESERVED_ACTIONS
    from group_foundation.access_control import OWNER_RESERVED_ACTIONS as extracted

    assert OWNER_RESERVED_ACTIONS is extracted
    assert "production.launch" in extracted
