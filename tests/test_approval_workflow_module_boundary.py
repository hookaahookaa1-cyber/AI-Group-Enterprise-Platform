"""Approval workflow boundary tests."""

def test_access_controller_composes_the_dedicated_approval_workflow():
    from group_foundation.access_control import AccessController
    from group_foundation.approval_workflow import ApprovalWorkflowMixin

    assert issubclass(AccessController, ApprovalWorkflowMixin)
    assert callable(AccessController.create_approval_request)
    assert callable(AccessController.decide_approval_request)
