"""Inbound Telegram normalization without an SDK or outbound network behavior."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .contracts import CommandSource, MobileCommand


_COMMAND = re.compile(r"^/([a-z][a-z0-9_]{0,39})(?:@[\w]+)?(?:\s+(.*))?$", re.IGNORECASE)


class TelegramNormalizationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class TelegramIncomingMessage:
    update_id: int
    paired_actor_ref: str | None
    text: str
    received_at: str
    business_id: str | None = None


class TelegramUpdateAdapter:
    """Converts a normalized, already-paired inbound message into a command.

    Raw Telegram user/chat identifiers are intentionally absent from the
    resulting command. Pairing and authorization are performed by the
    identity/application boundary, not by this transport adapter.
    """

    @staticmethod
    def normalize(message: TelegramIncomingMessage) -> MobileCommand:
        if not isinstance(message, TelegramIncomingMessage):
            raise TypeError("message must be a TelegramIncomingMessage")
        if isinstance(message.update_id, bool) or not isinstance(message.update_id, int) or message.update_id < 0:
            raise TelegramNormalizationError("A valid Telegram update identifier is required")
        if not isinstance(message.paired_actor_ref, str) or not message.paired_actor_ref.strip():
            raise TelegramNormalizationError("Telegram sender is not paired to an internal identity")
        if not isinstance(message.received_at, str) or not message.received_at.strip():
            raise TelegramNormalizationError("A receive timestamp is required")
        if not isinstance(message.text, str):
            raise TelegramNormalizationError("Text command is required")
        match = _COMMAND.fullmatch(message.text.strip())
        if match is None:
            raise TelegramNormalizationError("Unsupported command syntax")
        command_name = match.group(1).lower()
        tail = match.group(2) or ""
        arguments = tuple(tail.split()) if tail else ()
        update_ref = str(message.update_id)
        return MobileCommand(
            command_id=f"tg:{update_ref}",
            source=CommandSource.TELEGRAM,
            paired_actor_ref=message.paired_actor_ref,
            command_name=command_name,
            idempotency_key=f"telegram:update:{update_ref}",
            correlation_id=f"telegram:{update_ref}",
            received_at=message.received_at,
            business_id=message.business_id,
            arguments=arguments,
        )
