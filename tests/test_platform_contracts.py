import unittest
from ai_group_platform.contracts import ContractError,EventContract,EventContractRegistry,JsonKind
from ai_group_platform.events import EventEnvelope
class EventContractTests(unittest.TestCase):
    def setUp(self):
        self.registry=EventContractRegistry()
        self.registry.register(EventContract("trade.opportunity.created",1,{"opportunity_id":JsonKind.STRING,"score":JsonKind.NUMBER},{"region":JsonKind.STRING},max_payload_bytes=256))
    def event(self,payload,version=1): return EventEnvelope("trade.opportunity.created","TIA",payload,"corr-1",schema_version=version)
    def test_registered_payload_is_valid(self): self.assertTrue(self.registry.validate(self.event({"opportunity_id":"OP-1","score":0.92,"region":"MENA"})))
    def test_missing_or_unknown_fields_fail_closed(self):
        with self.assertRaises(ContractError): self.registry.validate(self.event({"score":0.9}))
        with self.assertRaises(ContractError): self.registry.validate(self.event({"opportunity_id":"OP-1","score":0.9,"secret":"x"}))
    def test_unknown_event_version_fails_closed(self):
        with self.assertRaises(ContractError): self.registry.validate(self.event({"opportunity_id":"OP-1","score":0.9},2))
    def test_boolean_is_not_accepted_as_number(self):
        with self.assertRaises(ContractError): self.registry.validate(self.event({"opportunity_id":"OP-1","score":True}))
    def test_oversized_payload_is_rejected(self):
        self.registry.register(EventContract("trade.opportunity.large",1,{"value":JsonKind.STRING},max_payload_bytes=4))
        with self.assertRaises(ContractError): self.registry.validate(EventEnvelope("trade.opportunity.large","TIA",{"value":"long"},"corr-3"))
    def test_versions_are_unique_and_monotonic(self):
        with self.assertRaises(ContractError): self.registry.register(EventContract("trade.opportunity.created",1,{}))
        self.registry.register(EventContract("trade.opportunity.created",2,{"id":JsonKind.STRING}))
        with self.assertRaises(ContractError): self.registry.register(EventContract("trade.opportunity.created",2,{}))
if __name__=="__main__": unittest.main()
