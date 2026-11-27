"""Validated event publication facade joining contracts and the durable outbox."""
from .contracts import EventContractRegistry
from .events import EventEnvelope
from .ports import EventOutboxPort

class ContractAwarePublisher:
    """Rejects unregistered or invalid event payloads before outbox persistence."""
    def __init__(self,registry: EventContractRegistry,outbox: EventOutboxPort):
        if registry is None or outbox is None: raise ValueError("registry and outbox are required")
        self.registry=registry
        self.outbox=outbox
    def publish(self,envelope: EventEnvelope,*,idempotency_key: str,available_at=None,commit=True) -> bool:
        self.registry.validate(envelope)
        return self.outbox.publish(envelope,idempotency_key=idempotency_key,available_at=available_at,commit=commit)
