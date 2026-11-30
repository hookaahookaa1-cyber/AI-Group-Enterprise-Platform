"""Tests for versioned and readiness-gated TIA provider registration."""
import unittest

from tia.provider_registry import (
    ProviderContract, ProviderKind, ProviderRegistration,
    ProviderRegistryError, TIAProviderRegistry,
)


class ProviderRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = TIAProviderRegistry()
        self.registration = ProviderRegistration(
            provider_id="fake-search", adapter=object(),
            contract=ProviderContract(
                kind=ProviderKind.DISCOVERY, contract_version="1.0",
                capabilities=frozenset({"company_search", "source_urls"}),
                accepted_data_classifications=frozenset({"public"}),
            ),
            enabled=True, ready=True, health="healthy", conformance_passed=True,
        )
        self.registry.register(self.registration)

    def resolve(self, **overrides):
        args = dict(
            kind=ProviderKind.DISCOVERY, provider_id="fake-search",
            contract_version="1.0",
            required_capabilities=frozenset({"company_search"}),
            data_classification="public",
        )
        args.update(overrides)
        return self.registry.resolve(**args)

    def test_resolves_compatible_ready_provider(self):
        self.assertIs(self.resolve(), self.registration)

    def test_missing_version_fails_closed(self):
        with self.assertRaises(ProviderRegistryError):
            self.resolve(contract_version="2.0")

    def test_registration_does_not_imply_readiness(self):
        registry = TIAProviderRegistry()
        unready = ProviderRegistration(
            provider_id="unready", adapter=object(),
            contract=self.registration.contract, enabled=True, ready=False,
            health="unknown", conformance_passed=True,
        )
        registry.register(unready)
        with self.assertRaises(ProviderRegistryError):
            registry.resolve(
                kind=ProviderKind.DISCOVERY, provider_id="unready",
                contract_version="1.0", required_capabilities=frozenset({"company_search"}),
                data_classification="public",
            )

    def test_cannot_widen_capabilities_or_classification(self):
        with self.assertRaises(ProviderRegistryError):
            self.resolve(required_capabilities=frozenset({"company_search", "browser"}))
        with self.assertRaises(ProviderRegistryError):
            self.resolve(data_classification="confidential")

    def test_duplicate_registration_is_rejected(self):
        with self.assertRaises(ProviderRegistryError):
            self.registry.register(self.registration)


if __name__ == "__main__":
    unittest.main()
