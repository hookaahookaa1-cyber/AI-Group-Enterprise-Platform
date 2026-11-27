import unittest

from tia.agents.model_routing import (
    ConfiguredModelRouter,
    DataClassification,
    ModelRoute,
    ModelRouteNotFound,
    ModelTarget,
    ModelTier,
    NoEligibleModel,
)


class ConfiguredModelRouterTests(unittest.TestCase):
    def setUp(self):
        self.targets = (
            ModelTarget("gemini-lite", "google", "gemini-flash-lite", ModelTier.FREE,
                        (DataClassification.PUBLIC, DataClassification.INTERNAL)),
            ModelTarget("gpt", "openai", "gpt-model", ModelTier.PAID,
                        (DataClassification.PUBLIC, DataClassification.INTERNAL, DataClassification.BUSINESS_CONFIDENTIAL)),
            ModelTarget("claude-review", "anthropic", "claude-model", ModelTier.PAID,
                        (DataClassification.PUBLIC, DataClassification.INTERNAL, DataClassification.BUSINESS_CONFIDENTIAL)),
        )
        self.router = ConfiguredModelRouter(
            targets=self.targets,
            routes=(ModelRoute("tia.agent.outreach", "gemini-lite", ("gpt", "claude-review")),
                    ModelRoute("tia.agent.commercial_analyst", "gpt", ("claude-review",))),
        )

    def test_free_primary_selected_for_internal_drafting(self):
        result = self.router.select(
            "tia.agent.outreach", data_classification=DataClassification.INTERNAL,
            available_target_ids=("gemini-lite", "gpt"), paid_usage_approved=False,
        )
        self.assertEqual(result.target.target_id, "gemini-lite")
        self.assertEqual(result.route_position, 0)

    def test_confidential_data_skips_free_tier_and_fails_closed_without_paid_approval(self):
        with self.assertRaises(NoEligibleModel):
            self.router.select(
                "tia.agent.outreach", data_classification=DataClassification.BUSINESS_CONFIDENTIAL,
                available_target_ids=("gemini-lite", "gpt", "claude-review"),
                paid_usage_approved=False,
            )

    def test_confidential_data_uses_configured_paid_fallback_only_after_approval(self):
        result = self.router.select(
            "tia.agent.outreach", data_classification=DataClassification.BUSINESS_CONFIDENTIAL,
            available_target_ids=("gemini-lite", "gpt", "claude-review"),
            paid_usage_approved=True,
        )
        self.assertEqual(result.target.target_id, "gpt")
        self.assertEqual(result.route_position, 1)

    def test_unavailable_primary_uses_only_configured_eligible_fallback(self):
        result = self.router.select(
            "tia.agent.commercial_analyst", data_classification=DataClassification.INTERNAL,
            available_target_ids=("claude-review",), paid_usage_approved=True,
        )
        self.assertEqual(result.target.target_id, "claude-review")

    def test_no_implicit_fallback_or_unknown_route(self):
        with self.assertRaises(NoEligibleModel):
            self.router.select(
                "tia.agent.commercial_analyst", data_classification=DataClassification.INTERNAL,
                available_target_ids=("gemini-lite",), paid_usage_approved=True,
            )
        with self.assertRaises(ModelRouteNotFound):
            self.router.select(
                "unknown", data_classification=DataClassification.PUBLIC,
                available_target_ids=("gemini-lite",),
            )

    def test_free_target_cannot_be_configured_for_confidential_data(self):
        with self.assertRaisesRegex(ValueError, "free-tier"):
            ModelTarget("unsafe", "google", "free-model", ModelTier.FREE,
                        (DataClassification.PUBLIC, DataClassification.BUSINESS_CONFIDENTIAL))

    def test_duplicate_and_unknown_route_targets_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            ModelRoute("workload", "gemini-lite", ("gemini-lite",))
        with self.assertRaisesRegex(ValueError, "unknown target"):
            ConfiguredModelRouter(targets=self.targets, routes=(ModelRoute("x", "missing"),))


if __name__ == "__main__":
    unittest.main()
