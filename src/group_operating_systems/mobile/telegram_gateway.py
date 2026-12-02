"""Secure, provider-neutral Telegram Owner command ingress.

This module accepts already-decoded Telegram updates. HTTP parsing and Telegram
SDK concerns stay in the API adapter; pairing, authorization, idempotency and
outbox publication are enforced here. No network calls or bot credentials.
"""
from __future__ import annotations

from dataclasses import dataclass
import hmac
import sqlite3
from typing import Protocol

from group_foundation.models import Scope
from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox
from .contracts import MobileCommand
from .telegram_adapter import TelegramIncomingMessage, TelegramUpdateAdapter


class TelegramGatewayError(RuntimeError):
    """Base class for safe, user-displayable ingress failures."""


class TelegramWebhookDenied(TelegramGatewayError):
    pass


class TelegramPairingDenied(TelegramGatewayError):
    pass


class TelegramCommandDenied(TelegramGatewayError):
    pass


class TelegramDuplicateUpdate(TelegramGatewayError):
    pass


class TelegramWebhookAuthenticator:
    """Constant-time validation for Telegram's configured webhook secret header."""

    def __init__(self, expected_secret: str) -> None:
        if not isinstance(expected_secret, str) or len(expected_secret) < 32:
            raise ValueError("Telegram webhook secret must contain at least 32 characters")
        self._expected = expected_secret

    def verify(self, supplied_secret: str | None) -> None:
        if not isinstance(supplied_secret, str) or not hmac.compare_digest(
            self._expected, supplied_secret
        ):
            raise TelegramWebhookDenied("Webhook authentication failed")


@dataclass(frozen=True, slots=True)
class TelegramPrincipal:
    """Trusted result of pre-enrolled sender+chat pairing."""

    actor_ref: str
    scope: Scope

    def __post_init__(self) -> None:
        if not isinstance(self.actor_ref, str) or not self.actor_ref.strip():
            raise ValueError("actor_ref is required")
        if not isinstance(self.scope, Scope):
            raise TypeError("scope must be a Foundation Scope")


@dataclass(frozen=True, slots=True)
class TelegramInboundUpdate:
    """Minimal decoded Telegram update; raw IDs never leave the ingress boundary."""

    update_id: int
    sender_id: str
    chat_id: str
    text: str
    received_at: str
    document_file_id: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.update_id, bool) or not isinstance(self.update_id, int) or self.update_id < 0:
            raise ValueError("update_id must be a non-negative integer")
        for name in ("sender_id", "chat_id", "received_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.text, str):
            raise ValueError("text must be a string")
        if self.document_file_id is not None and (
            not isinstance(self.document_file_id, str) or not self.document_file_id.strip()
        ):
            raise ValueError("document_file_id must be a non-empty string")


class TelegramPairingPort(Protocol):
    def resolve(self, *, sender_id: str, chat_id: str) -> TelegramPrincipal | None:
        """Resolve an exact, pre-enrolled sender+chat pair; never self-register."""
        ...


class TelegramCommandAuthorizationPort(Protocol):
    def authorize(self, principal: TelegramPrincipal, command: MobileCommand) -> None:
        """Perform fresh Foundation authorization for exact actor and scope."""
        ...


class TelegramDocumentIntakePort(Protocol):
    def stage(
        self, update: TelegramInboundUpdate, *, principal: TelegramPrincipal
    ) -> str:
        """Idempotently scan/import the file and return an internal document ref.

        Implementations must enforce size/type limits, malware/content inspection,
        private storage and update_id idempotency. Never return Telegram file IDs.
        """
        ...


_ROUTE_TARGETS = frozenset({"ceo", "legal", "marketing", "commercial", "technical"})
_ALLOWED_COMMANDS = frozenset({
    "status", "report", "companies", "offers", "pause", "resume",
    "new_request", "file", "ceo", "legal", "marketing", "commercial",
    "technical", "to", "help",
})


def _route_command(command: MobileCommand) -> tuple[str, tuple[str, ...], str | None]:
    """Return normalized action, arguments and optional department target."""
    name, args = command.command_name, command.arguments
    if name not in _ALLOWED_COMMANDS:
        raise TelegramCommandDenied("This command is not enabled")
    if name == "to":
        if len(args) < 2 or args[0].lower() not in _ROUTE_TARGETS:
            raise TelegramCommandDenied("Use /to ceo|legal|marketing|commercial|technical followed by a task")
        return "route_task", tuple(args[1:]), args[0].lower()
    if name in _ROUTE_TARGETS:
        if not args:
            raise TelegramCommandDenied("A task description is required")
        return "route_task", args, name
    if name in {"new_request", "file"} and not args and name == "new_request":
        raise TelegramCommandDenied("A request description is required")
    if name == "file" and not args:
        # A document-only update is allowed; the intake adapter supplies its ref.
        return "file", (), None
    return name, args, None


class TelegramOwnerCommandGateway:
    """Authenticate, pair, authorize, deduplicate and enqueue one Owner command."""

    def __init__(
        self,
        *,
        authenticator: TelegramWebhookAuthenticator,
        pairing: TelegramPairingPort,
        authorizer: TelegramCommandAuthorizationPort,
        inbox_connection: sqlite3.Connection,
        outbox: SQLiteEventOutbox,
        document_intake: TelegramDocumentIntakePort | None = None,
    ) -> None:
        if inbox_connection is not outbox.db:
            raise ValueError("Telegram inbox and event outbox must share one database connection")
        if inbox_connection.in_transaction:
            raise RuntimeError(
                "Telegram gateway schema initialization cannot join an active caller transaction"
            )
        self.authenticator = authenticator
        self.pairing = pairing
        self.authorizer = authorizer
        self.db = inbox_connection
        self.outbox = outbox
        self.document_intake = document_intake
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS telegram_owner_inbox("
            "update_id INTEGER PRIMARY KEY, actor_ref TEXT NOT NULL, business_id TEXT NOT NULL,"
            "command_id TEXT NOT NULL, event_id TEXT NOT NULL, accepted_at TEXT NOT NULL)"
        )
        self.db.commit()

    def receive(
        self, update: TelegramInboundUpdate, *, webhook_secret: str | None
    ) -> str:
        """Return event ID on acceptance; duplicate updates are safely rejected."""
        self.authenticator.verify(webhook_secret)
        principal = self.pairing.resolve(sender_id=update.sender_id, chat_id=update.chat_id)
        if principal is None:
            raise TelegramPairingDenied("This Telegram account is not paired to an Owner identity")
        if not principal.scope.business_id:
            raise TelegramCommandDenied("A Business scope must be selected before issuing commands")

        text = update.text.strip()
        if not text and update.document_file_id:
            text = "/file"
        message = TelegramIncomingMessage(
            update_id=update.update_id,
            paired_actor_ref=principal.actor_ref,
            text=text,
            received_at=update.received_at,
            business_id=principal.scope.business_id,
        )
        command = TelegramUpdateAdapter.normalize(message)
        action, arguments, target = _route_command(command)
        normalized = MobileCommand(
            command_id=command.command_id,
            source=command.source,
            paired_actor_ref=command.paired_actor_ref,
            command_name=action,
            idempotency_key=command.idempotency_key,
            correlation_id=command.correlation_id,
            received_at=command.received_at,
            business_id=command.business_id,
            arguments=arguments,
        )
        self.authorizer.authorize(principal, normalized)

        document_ref = None
        if update.document_file_id is not None:
            if self.document_intake is None:
                raise TelegramCommandDenied("Secure document intake is not configured")
            document_ref = self.document_intake.stage(update, principal=principal)
            if not isinstance(document_ref, str) or not document_ref.strip():
                raise TelegramGatewayError("Document intake did not return an internal reference")
        elif action == "file":
            raise TelegramCommandDenied("Attach a document to use /file")

        payload = {
            "actor_ref": principal.actor_ref,
            "command_id": normalized.command_id,
            "command_name": action,
            "arguments": list(arguments),
            "target_department": target,
            "document_ref": document_ref,
            "source": "telegram",
            "source_update_id": update.update_id,
            "requires_confirmation": action in {"pause", "resume"},
        }
        envelope = EventEnvelope(
            event_type="mobile.telegram.owner_command.accepted",
            business_id=principal.scope.business_id,
            correlation_id=normalized.correlation_id,
            payload=payload,
        )
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute(
                "INSERT INTO telegram_owner_inbox(update_id,actor_ref,business_id,command_id,event_id,accepted_at) "
                "VALUES(?,?,?,?,?,?)",
                (update.update_id, principal.actor_ref, principal.scope.business_id,
                 normalized.command_id, envelope.event_id, update.received_at),
            )
            published = self.outbox.publish(
                envelope,
                idempotency_key=f"telegram:update:{update.update_id}",
                commit=False,
            )
            if not published:
                raise TelegramDuplicateUpdate("This Telegram update already has an outbox event")
            self.db.commit()
        except sqlite3.IntegrityError as exc:
            if self.db.in_transaction:
                self.db.rollback()
            raise TelegramDuplicateUpdate("This Telegram update was already received") from exc
        except Exception:
            if self.db.in_transaction:
                self.db.rollback()
            raise
        return envelope.event_id
