"""Compatibility tests for the extracted registry service module."""

def test_legacy_service_import_reexports_extracted_registry_service():
    from group_foundation.services import RegistryService as legacy
    from group_foundation.registry_service import RegistryService as extracted

    assert legacy is extracted
