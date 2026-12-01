"""Explicit Owner-approved permission catalogue fixtures for unit tests."""

PERMISSIONS = (
    ("business:read", "Read business records", False),
    ("finance.commit", "Commit a finance action", True),
    ("legal.execute", "Execute a legal action", True),
    ("contract.bind", "Bind the organization to a contract", True),
    ("subscription.activate", "Activate a paid subscription", True),
    ("strategy.restructure", "Approve a strategic restructure", True),
    ("production.launch", "Authorize production launch", True),
    ("company.registry.create", "Create a platform Company record", True),
    ("company.factory.post_preflight_decide", "Approve the exact post-preflight Company Factory next stage", True),
)


def seed_permission_catalogue(app):
    for permission_id, description, owner_reserved in PERMISSIONS:
        if permission_id in app.repository.permission_catalog:
            continue
        app.create_permission_definition(
            permission_id=permission_id,
            description=description,
            owner_reserved=owner_reserved,
            actor_id="OWNER",
        )
        app.transition_permission_definition(
            permission_id, target="active", actor_id="OWNER",
        )
        if owner_reserved:
            for business_id in tuple(app.repository.businesses):
                rule_id = f"AR-{permission_id}-{business_id}"
                app.create_authority_rule(
                    rule_id=rule_id, action=permission_id,
                    scope_key=f"business:{business_id}",
                    approver_type="OWNER_ONLY",
                    independent_review_required=(permission_id == "company.factory.post_preflight_decide"), actor_id="OWNER",
                )
                app.transition_authority_rule(
                    rule_id, target="active", actor_id="OWNER",
                )
