"""Secure Telegram Owner message intake for text and voice-note conversations.

This adapter stages transport content and publishes a versioned, scoped event.
It does not interpret requests, create tasks, execute tools, or contact Telegram.
"""
from __future__ import annotations

from dataclasses import dataclass
import sqlite3
from typing import Protocol

from group_foundation.models import Scope
from ai_group_platform.contracts import EventContract, EventContractRegistry, JsonKind
from ai_group_platform.events import EventEnvelope, SQLiteEventOutbox
from ai_group_platform.publisher import ContractAwarePublisher

from .telegram_gateway import (
    TelegramPairingPort,
    TelegramPrincipal,
    TelegramWebhookAuthenticator,
)


OWNER_MESSAGE_EVENT_TYPE = "mobile.telegram.owner_message.accepted"
MAX_TEXT_CHARACTERS = 4000
MAX_VOICE_DURATION_SECONDS = 300


class TelegramOwnerMessageError(RuntimeError):
    """Base class for safe Owner-message intake failures."""


class TelegramOwnerMessageDenied(TelegramOwnerMessageError):
    pass


class TelegramDuplicateOwnerMessage(TelegramOwnerMessageError):
    pass


@dataclass(frozen=True, slots=True)
class TelegramOwnerMessageUpdate:
    """Decoded Telegram update; raw transport identifiers stay inside intake."""

    update_id: int
    sender_id: str
    chat_id: str
    received_at: str
    text: str | None = None
    voice_file_id: str | None = None
    voice_mime_type: str | None = None
    voice_duration_seconds: int | None = None

    def __post_init__(self) -> None:
        if isinstance(self.update_id, bool) or not isinstance(self.update_id, int) or self.update_id < 0:
            raise ValueError("update_id must be a non-negative integer")
        for name in ("sender_id", "chat_id", "received_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")

        has_text = self.text is not None
        has_voice = self.voice_file_id is not None
        if has_text == has_voice:
            raise ValueError("exactly one of text or voice_file_id must be supplied")

        if has_text:
            if not isinstance(self.text, str) or not self.text.strip():
                raise ValueError("text messages cannot be empty")
            if len(self.text) > MAX_TEXT_CHARACTERS:
                raise ValueError("text message exceeds the supported length")
            if self.voice_mime_type is not None or self.voice_duration_seconds is not None:
                raise ValueError("voice metadata cannot accompany a text message")

        if has_voice:
            if not isinstance(self.voice_file_id, str) or not self.voice_file_id.strip():
                raise ValueError("voice_file_id must be a non-empty string")
            if self.voice_mime_type is not None and (
                not isinstance(self.voice_mime_type, str) or not self.voice_mime_type.strip()
            ):
                raise ValueError("voice_mime_type must be a non-empty string when supplied")
            duration = self.voice_duration_seconds
            if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= MAX_VOICE_DURATION_SECONDS:
                raise ValueError("voice duration must be between 1 and 300 seconds")


@dataclass(frozen=True, slots=True)
class TelegramOwnerMessageIntent:
    """Safe metadata presented to authorization before any media is downloaded."""

    message_id: str
    message_kind: str
    source_update_id: int
    received_at: str
    text: str | None = None

    def __post_init__(self) -> None:
        if self.message_kind not in {"text", "voice_note"}:
            raise ValueError("unsupported Owner message kind")
        if not self.message_id.strip() or not self.received_at.strip():
            raise ValueError("message_id and received_at are required")
        if isinstance(self.source_update_id, bool) or self.source_update_id < 0:
            raise ValueError("source_update_id must be non-negative")
        if self.message_kind == "text" and (not isinstance(self.text, str) or not self.text.strip()):
            raise ValueError("text content is required for text messages")
        if self.message_kind == "voice_note" and self.text is not None:
            raise ValueError("voice-note intents cannot contain text")


class TelegramOwnerMessageAuthorizationPort(Protocol):
    def authorize_message(
        self, principal: TelegramPrincipal, message: TelegramOwnerMessageIntent
    ) -> None:
        """Revalidate active identity, exact Business scope and message permission."""
        ...


class TelegramVoiceNoteIntakePort(Protocol):
    def stage(
        self, update: TelegramOwnerMessageUpdate, *, principal: TelegramPrincipal
    ) -> str:
        """Securely fetch, inspect and privately store voice media; return an opaque ref.

        Implementations must enforce download limits, media validation, malware/content
        inspection, private/quarantine storage and update-level idempotency. The
        Telegram file ID and any provider URL must never be returned or persisted.
        """
        ...


class TelegramOwnerMessagePublisherPort(Protocol):
    def publish(
        self, envelope: EventEnvelope, *, idempotency_key: str, commit: bool = True
    ) -> bool:
        ...


def telegram_owner_message_event_contract() -> EventContract:
    """Canonical v1 contract for Telegram-originated Owner conversation messages."""

    return EventContract(
        event_type=OWNER_MESSAGE_EVENT_TYPE,
        schema_version=1,
        required_fields={
            "actor_ref": JsonKind.STRING,
            "message_id": JsonKind.STRING,
            "message_kind": JsonKind.STRING,
            "source": JsonKind.STRING,
            "source_update_id": JsonKind.INTEGER,
            "received_at": JsonKind.STRING,
        },
        optional_fields={
            "text": JsonKind.STRING,
            "internal_content_ref": JsonKind.STRING,
        },
        max_payload_bytes=16384,
    )


class TelegramOwnerMessageGateway:
    """Authenticate, authorize, stage and enqueue text/voice messages exactly once.

    CEO conversation handling and outbound replies are intentionally downstream.
    """

    def __init__(
        self,
        *,
        authenticator: TelegramWebhookAuthenticator,
        pairing: TelegramPairingPort,
        authorizer: TelegramOwnerMessageAuthorizationPort,
        voice_intake: TelegramVoiceNoteIntakePort | None,
        inbox_connection: sqlite3.Connection,
        outbox: SQLiteEventOutbox,
        contract_registry: EventContractRegistry,
    ) -> None:
        if inbox_connection is not outbox.db:
            raise ValueError("Telegram message inbox and outbox must share one database connection")
        if inbox_connection.in_transaction:
            raise RuntimeError("Telegram message gateway cannot initialize inside an active transaction")
        if not contract_registry.supports_event_type(OWNER_MESSAGE_EVENT_TYPE):
            contract_registry.register(telegram_owner_message_event_contract())
        self.authenticator = authenticator
        self.pairing = pairing
        self.authorizer = authorizer
        self.voice_intake = voice_intake
        self.db = inbox_connection
        self.outbox = outbox
        self.publisher = ContractAwarePublisher(contract_registry, outbox)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS telegram_owner_message_inbox("
            "update_id INTEGER PRIMARY KEY, actor_ref TEXT NOT NULL, business_id TEXT NOT NULL,"
            "message_id TEXT NOT NULL, event_id TEXT NOT NULL, accepted_at TEXT NOT NULL)"
        )
        self.db.commit()

    def receive(
        self, update: TelegramOwnerMessageUpdate, *, webhook_secret: str | None
    ) -> str:
        """Accept one authorized text/voice message and return its event ID."""

        self.authenticator.verify(webhook_secret)
        principal = self.pairing.resolve(sender_id=update.sender_id, chat_id=update.chat_id)
        if principal is None:
            raise TelegramOwnerMessageDenied("This Telegram account is not paired to an Owner identity")
        if not isinstance(principal.scope, Scope) or not principal.scope.business_id:
            raise TelegramOwnerMessageDenied("A Business scope must be selected before messaging the CEO")

        message_kind = "text" if update.text is not None else "voice_note"
        message_id = f"telegram-message:{update.update_id}"
        intent = TelegramOwnerMessageIntent(
            message_id=message_id,
            message_kind=message_kind,
            source_update_id=update.update_id,
            received_at=update.received_at,
            text=update.text.strip() if update.text is not None else None,
        )
        self.authorizer.authorize_message(principal, intent)
        # Avoid repeating secure media staging on ordinary webhook retries.
        existing = self.db.execute(
            "SELECT 1 FROM telegram_owner_message_inbox WHERE update_id=?",
            (update.update_id,),
        ).fetchone()
        if existing is not None:
            raise TelegramDuplicateOwnerMessage("This Telegram update was already received")

        internal_content_ref = None
        if message_kind == "voice_note":
            if self.voice_intake is None:
                raise TelegramOwnerMessageDenied("Secure voice-note intake is not configured")
            internal_content_ref = self.voice_intake.stage(update, principal=principal)
            if (
                not isinstance(internal_content_ref, str)
                or not internal_content_ref.strip()
                or len(internal_content_ref) > 512
                or internal_content_ref == update.voice_file_id
                or internal_content_ref.lower().startswith(("http://", "https://"))
            ):
                raise TelegramOwnerMessageError(
                    "Voice intake must return a bounded opaque internal content reference"
                )

        payload = {
            "actor_ref": principal.actor_ref,
            "message_id": message_id,
            "message_kind": message_kind,
            "source": "telegram",
            "source_update_id": update.update_id,
            "received_at": update.received_at,
        }
        if intent.text is not None:
            payload["text"] = intent.text
        if internal_content_ref is not None:
            payload["internal_content_ref"] = internal_content_ref

        envelope = EventEnvelope(
            event_type=OWNER_MESSAGE_EVENT_TYPE,
            business_id=principal.scope.business_id,
            correlation_id=f"telegram-message:{update.update_id}",
            payload=payload,
        )
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute(
                "INSERT INTO telegram_owner_message_inbox"
                "(update_id,actor_ref,business_id,message_id,event_id,accepted_at) "
                "VALUES(?,?,?,?,?,?)",
                (
                    update.update_id,
                    principal.actor_ref,
                    principal.scope.business_id,
                    message_id,
                    envelope.event_id,
                    update.received_at,
                ),
            )
            published = self.publisher.publish(
                envelope,
                idempotency_key=f"telegram:owner-message:{update.update_id}",
                commit=False,
            )
            if not published:
                raise TelegramDuplicateOwnerMessage("This Telegram message was already accepted")
            self.db.commit()
        except sqlite3.IntegrityError as exc:
            if self.db.in_transaction:
                self.db.rollback()
            raise TelegramDuplicateOwnerMessage("This Telegram update was already received") from exc
        except Exception:
            if self.db.in_transaction:
                self.db.rollback()
            raise
        return envelope.event_id
