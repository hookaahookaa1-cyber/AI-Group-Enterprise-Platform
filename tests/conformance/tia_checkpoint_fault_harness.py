"""Deterministic fault wrapper for TIA checkpoint-store adapter conformance tests.

This harness exercises provider-port behavior. It is not evidence of durable
storage, independent administration, restore safety, or anti-rollback.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

@dataclass
class FaultPlan:
    fail_next_read: bool = False
    lose_next_checkpoint_ack: bool = False
    lose_next_epoch_ack: bool = False
    fail_next_checkpoint_before_commit: bool = False
    fail_next_epoch_before_commit: bool = False

class TIAWitnessCheckpointFaultHarness:
    """Transparent store decorator with deterministic one-shot failure points."""
    def __init__(self, inner: Any) -> None:
        required = ("read_checkpoint", "advance_checkpoint", "advance_epoch")
        if any(not callable(getattr(inner, name, None)) for name in required):
            raise TypeError("inner store does not implement TIAWitnessCheckpointStore")
        self.inner = inner
        self.faults = FaultPlan()

    def read_checkpoint(self, scope_ref: str, stream_id: str):
        if self.faults.fail_next_read:
            self.faults.fail_next_read = False
            raise ConnectionError("injected authoritative checkpoint read failure")
        return self.inner.read_checkpoint(scope_ref, stream_id)

    def advance_checkpoint(self, *, expected, candidate):
        if self.faults.fail_next_checkpoint_before_commit:
            self.faults.fail_next_checkpoint_before_commit = False
            raise ConnectionError("injected checkpoint CAS failure before commit")
        result = self.inner.advance_checkpoint(expected=expected, candidate=candidate)
        if self.faults.lose_next_checkpoint_ack:
            self.faults.lose_next_checkpoint_ack = False
            raise TimeoutError("injected lost checkpoint CAS acknowledgement after commit")
        return result

    def advance_epoch(self, *, expected, transition, target):
        if self.faults.fail_next_epoch_before_commit:
            self.faults.fail_next_epoch_before_commit = False
            raise ConnectionError("injected epoch CAS failure before commit")
        result = self.inner.advance_epoch(expected=expected, transition=transition, target=target)
        if self.faults.lose_next_epoch_ack:
            self.faults.lose_next_epoch_ack = False
            raise TimeoutError("injected lost epoch CAS acknowledgement after commit")
        return result

    def __getattr__(self, name: str):
        return getattr(self.inner, name)
