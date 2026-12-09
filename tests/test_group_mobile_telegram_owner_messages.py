"""Security, scope and idempotency tests for Telegram Owner message intake."""

import sqlite3
import unittest

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.events import SQLiteEventOutbox
from group_foundation.models import Scope
from group_operating_systems.mobile.telegram_gateway import (
    TelegramPrincipal,
    TelegramWebhookAuthenticator,
    TelegramWebhookDenied,
)
from group_operating_systems.mobile.telegram_owner_messages import (
    OWNER_MESSAGE_EVENT_TYPE,
    TelegramDuplicateOwnerMessage,
    TelegramOwnerMessageDenied,
    TelegramOwnerMessageGateway,
    TelegramOwnerMessageIntent,
    TelegramOwnerMessageUpdate,
    telegram_owner_message_event_contract,
)


SECRET = "x" * 48


class Pairing:
    def __init__(self, principal=None):
        self.principal = principal
        self.calls = []

    def resolve(self, *, sender_id, chat_id):
        self.calls.append((sender_id, chat_id))
        if sender_id == "sender-1" and chat_id == "chat-1":
            return self.principal
        return None


class Authorizer:
    def __init__(self, deny=False):
        self.deny = deny
        self.calls = []

    def authorize_message(self, principal, message):
        self.calls.append((principal, message))
        if self.deny:
            raise PermissionError("message denied")


class VoiceIntake:
    def __init__(self):
        self.calls = []

    def stage(self, update, *, principal):
        self.calls.append((update.update_id, update.voice_file_id, principal.actor_ref))
        return f"internal-audio:{update.update_id}"


class TelegramOwnerMessageGatewayTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db)
        self.principal = TelegramPrincipal(
            actor_ref="principal:owner-1",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.pairing = Pairing(self.principal)
        self.authorizer = Authorizer()
        self.voice_intake = VoiceIntake()
        registry = EventContractRegistry()
        registry.register(telegram_owner_message_event_contract())
        self.gateway = TelegramOwnerMessageGateway(
            authenticator=TelegramWebhookAuthenticator(SECRET),
            pairing=self.pairing,
            authorizer=self.authorizer,
            voice_intake=self.voice_intake,
            inbox_connection=self.db,
            outbox=self.outbox,
            contract_registry=registry,
        )

    def tearDown(self):
        self.db.close()

    def text_update(self, update_id=100, text="راجع التقرير وقل لي رأيك"):
        return TelegramOwnerMessageUpdate(
            update_id=update_id,
            sender_id="sender-1",
            chat_id="chat-1",
            received_at="2026-12-09T10:00:00+02:00",
            text=text,
        )

    def voice_update(self, update_id=101):
        return TelegramOwnerMessageUpdate(
            update_id=update_id,
            sender_id="sender-1",
            chat_id="chat-1",
            received_at="2026-12-09T10:01:00+02:00",
            voice_file_id="telegram-secret-file-id",
            voice_mime_type="audio/ogg",
            voice_duration_seconds=42,
        )

    def test_plain_text_is_accepted_as_conversation_message_not_task(self):
        event_id = self.gateway.receive(self.text_update(), webhook_secret=SECRET)
        delivery = self.outbox.get(event_id)
        self.assertIsNotNone(delivery)
        envelope = delivery.envelope
        self.assertEqual(envelope.event_type, OWNER_MESSAGE_EVENT_TYPE)
        self.assertEqual(envelope.business_id, "BUS-001")
        self.assertEqual(envelope.payload["message_kind"], "text")
        self.assertEqual(envelope.payload["text"], "راجع التقرير وقل لي رأيك")
        self.assertEqual(envelope.payload["actor_ref"], "principal:owner-1")
        self.assertNotIn("task_ref", envelope.payload)
        self.assertNotIn("command_name", envelope.payload)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM telegram_owner_message_inbox").fetchone()[0],
            1,
        )
        self.assertEqual(len(self.authorizer.calls), 1)

    def test_voice_note_is_staged_and_only_internal_reference_is_published(self):
        event_id = self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        envelope = self.outbox.get(event_id).envelope
        self.assertEqual(envelope.payload["message_kind"], "voice_note")
        self.assertEqual(envelope.payload["internal_content_ref"], "internal-audio:101")
        self.assertNotIn("telegram-secret-file-id", envelope.encode())
        self.assertEqual(
            self.voice_intake.calls,
            [(101, "telegram-secret-file-id", "principal:owner-1")],
        )
        self.assertNotIn("text", envelope.payload)
        self.assertNotIn("command_name", envelope.payload)
        self.assertNotIn("task_ref", envelope.payload)

    def test_voice_retry_does_not_repeat_secure_media_staging(self):
        self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        with self.assertRaises(TelegramDuplicateOwnerMessage):
            self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        self.assertEqual(len(self.voice_intake.calls), 1)

    def test_voice_intake_cannot_return_a_raw_url_or_telegram_file_id(self):
        class UnsafeVoiceIntake:
            def stage(self, update, *, principal):
                return "https://example.invalid/private-audio"

        self.gateway.voice_intake = UnsafeVoiceIntake()
        with self.assertRaisesRegex(RuntimeError, "opaque internal content reference"):
            self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            0,
        )

    def test_webhook_secret_is_required(self):
        with self.assertRaises(TelegramWebhookDenied):
            self.gateway.receive(self.text_update(), webhook_secret="wrong")
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            0,
        )

    def test_unpaired_sender_is_denied_before_authorization(self):
        self.gateway.pairing = Pairing(None)
        with self.assertRaises(TelegramOwnerMessageDenied):
            self.gateway.receive(self.text_update(), webhook_secret=SECRET)
        self.assertEqual(self.authorizer.calls, [])

    def test_authorization_denial_prevents_voice_download(self):
        self.gateway.authorizer = Authorizer(deny=True)
        with self.assertRaises(PermissionError):
            self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        self.assertEqual(self.voice_intake.calls, [])
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            0,
        )

    def test_voice_note_fails_closed_without_secure_intake(self):
        self.gateway.voice_intake = None
        with self.assertRaises(TelegramOwnerMessageDenied):
            self.gateway.receive(self.voice_update(), webhook_secret=SECRET)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            0,
        )

    def test_duplicate_update_is_not_published_twice(self):
        first = self.gateway.receive(self.text_update(), webhook_secret=SECRET)
        with self.assertRaises(TelegramDuplicateOwnerMessage):
            self.gateway.receive(self.text_update(), webhook_secret=SECRET)
        self.assertIsNotNone(self.outbox.get(first))
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM telegram_owner_message_inbox").fetchone()[0],
            1,
        )
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            1,
        )

    def test_voice_update_requires_bounded_duration_and_exactly_one_content_type(self):
        with self.assertRaises(ValueError):
            self.voice_update().__class__(
                update_id=102,
                sender_id="sender-1",
                chat_id="chat-1",
                received_at="2026-12-09T10:02:00+02:00",
                voice_file_id="file",
                voice_duration_seconds=301,
            )
        with self.assertRaises(ValueError):
            self.voice_update().__class__(
                update_id=103,
                sender_id="sender-1",
                chat_id="chat-1",
                received_at="2026-12-09T10:02:00+02:00",
                text="hello",
                voice_file_id="file",
                voice_duration_seconds=10,
            )

    def test_message_contract_rejects_unexpected_fields(self):
        from ai_group_platform.events import EventEnvelope
        from ai_group_platform.contracts import ContractError

        envelope = EventEnvelope(
            event_type=OWNER_MESSAGE_EVENT_TYPE,
            business_id="BUS-001",
            correlation_id="telegram-message:999",
            payload={
                "actor_ref": "principal:owner-1",
                "message_id": "telegram-message:999",
                "message_kind": "text",
                "source": "telegram",
                "source_update_id": 999,
                "received_at": "2026-12-09T10:00:00+02:00",
                "text": "hello",
                "unexpected": "not-allowed",
            },
        )
        with self.assertRaises(ContractError):
            self.gateway.publisher.registry.validate(envelope)


if __name__ == "__main__":
    unittest.main()
