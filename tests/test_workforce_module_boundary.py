"""Compatibility tests for the extracted workforce lifecycle module."""

def test_legacy_service_import_reexports_extracted_workforce_service():
    from group_foundation.services import IdentityLifecycleService as legacy
    from group_foundation.workforce_identity import IdentityLifecycleService as extracted

    assert legacy is extracted
