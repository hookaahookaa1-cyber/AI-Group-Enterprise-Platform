import unittest

from tia.agents.catalog import (
    AgentRoleSpec,
    RoleCatalog,
    SkillSpec,
    TIA_ROLE_CATALOG,
)


class TIARoleCatalogTests(unittest.TestCase):
    def test_catalog_contains_seven_logical_tia_roles(self):
        roles = TIA_ROLE_CATALOG.list_roles()
        self.assertEqual(len(roles), 7)
        self.assertEqual(
            {role.role_id for role in roles},
            {
                "tia.agent.orchestrator",
                "tia.agent.request_manager",
                "tia.agent.discovery",
                "tia.agent.website_intelligence",
                "tia.agent.verification",
                "tia.agent.outreach",
                "tia.agent.commercial_analyst",
            },
        )

    def test_every_role_references_defined_skills_and_contracts(self):
        skill_ids = {skill.skill_id for skill in TIA_ROLE_CATALOG.list_skills()}
        for role in TIA_ROLE_CATALOG.list_roles():
            self.assertTrue(set(role.skill_ids).issubset(skill_ids))
            self.assertTrue(role.input_contracts)
            self.assertTrue(role.output_contracts)
            self.assertTrue(role.prohibited_actions)

    def test_outreach_cannot_send_or_accept_offers(self):
        role = TIA_ROLE_CATALOG.get_role("tia.agent.outreach")
        self.assertIn("message.send.without_approval", role.prohibited_actions)
        self.assertIn("offer.accept", role.prohibited_actions)
        self.assertIn("every external commercial dispatch", role.human_approval_gates)

    def test_commercial_analyst_cannot_invent_or_commit(self):
        role = TIA_ROLE_CATALOG.get_role("tia.agent.commercial_analyst")
        self.assertIn("price.invent", role.prohibited_actions)
        self.assertIn("offer.accept", role.prohibited_actions)
        self.assertIn("commercial.commitment", role.prohibited_actions)

    def test_discovery_is_not_verification_or_outreach(self):
        role = TIA_ROLE_CATALOG.get_role("tia.agent.discovery")
        self.assertIn("identity.verify.from.search_snippet", role.prohibited_actions)
        self.assertIn("outreach.send", role.prohibited_actions)

    def test_catalog_rejects_unknown_skill_references(self):
        skill = SkillSpec("tia.skill.one", "One", "A test skill", ("accuracy",))
        role = AgentRoleSpec(
            "tia.agent.test", "Test", "Test role", ("tia.skill.missing",),
            ("read",), ("write",), ("approval",), ("Input",), ("Output",),
        )
        with self.assertRaises(ValueError):
            RoleCatalog((skill,), (role,))

    def test_role_rejects_capability_that_is_also_prohibited(self):
        with self.assertRaises(ValueError):
            AgentRoleSpec(
                "tia.agent.test", "Test", "Test role", ("tia.skill.one",),
                ("send",), ("send",), ("approval",), ("Input",), ("Output",),
            )

    def test_catalog_is_not_an_execution_or_permission_grant(self):
        role = TIA_ROLE_CATALOG.get_role("tia.agent.discovery")
        self.assertFalse(hasattr(role, "execute"))
        self.assertFalse(hasattr(role, "grant_permission"))


if __name__ == "__main__":
    unittest.main()
