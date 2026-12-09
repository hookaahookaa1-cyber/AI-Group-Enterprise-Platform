"""Security and idempotency tests for the Telegram Owner command gateway."""

import sqlite3
import unittest

from ai_group_platform.events import SQLiteEventOutbox
from group_foundation.models import Scope
from group_operating_systems.mobile import (
    TelegramCommandDenied,
    TelegramDuplicateUpdate,
    TelegramInboundUpdate,
    TelegramOwnerCommandGateway,
    TelegramPairingDenied,
    TelegramPrincipal,
    TelegramWebhookAuthenticator,
    TelegramWebhookDenied,
)


SECRET = "x" * 48


class Pairing:
    def __init__(self, principal=None):
        self.principal = principal

    def resolve(self, *, sender_id, chat_id):
        if sender_id == "sender-1" and chat_id == "chat-1":
            return self.principal
        return None


class Authorizer:
    def __init__(self, deny=False):
        self.deny = deny
        self.calls = []

    def authorize(self, principal, command):
        self.calls.append((principal, command))
        if self.deny:
            raise PermissionError("denied")


class DocumentIntake:
    def __init__(self):
        self.calls = []

    def stage(self, update, *, principal):
        self.calls.append((update.update_id, principal.actor_ref))
        return f"doc-internal:{update.update_id}"


class TelegramOwnerGatewayTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.outbox = SQLiteEventOutbox(self.db)
        self.principal = TelegramPrincipal(
            actor_ref="principal:owner-1",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.authorizer = Authorizer()
        self.documents = DocumentIntake()
        self.gateway = TelegramOwnerCommandGateway(
            authenticator=TelegramWebhookAuthenticator(SECRET),
            pairing=Pairing(self.principal),
            authorizer=self.authorizer,
            inbox_connection=self.db,
            outbox=self.outbox,
            document_intake=self.documents,
        )

    def tearDown(self):
        self.db.close()

    def update(self, update_id=100, text="/status", document_file_id=None):
        return TelegramInboundUpdate(
            update_id=update_id,
            sender_id="sender-1",
            chat_id="chat-1",
            text=text,
            received_at="2026-11-28T10:00:00+00:00",
            document_file_id=document_file_id,
        )

    def test_webhook_secret_is_required_and_constant_time_checked(self):
        with self.assertRaises(TelegramWebhookDenied):
            self.gateway.receive(self.update(), webhook_secret="wrong")
        with self.assertRaises(TelegramWebhookDenied):
            self.gateway.receive(self.update(), webhook_secret=None)

    def test_unpaired_sender_is_rejected_before_authorization(self):
        self.gateway.pairing = Pairing(None)
        with self.assertRaises(TelegramPairingDenied):
            self.gateway.receive(self.update(), webhook_secret=SECRET)
        self.assertEqual(self.authorizer.calls, [])

    def test_command_is_authorized_and_published_once(self):
        event_id = self.gateway.receive(self.update(), webhook_secret=SECRET)
        delivery = self.outbox.get(event_id)
        self.assertIsNotNone(delivery)
        self.assertEqual(delivery.envelope.event_type, "mobile.telegram.owner_command.accepted")
        self.assertEqual(delivery.envelope.business_id, "BUS-001")
        self.assertEqual(delivery.envelope.payload["actor_ref"], "principal:owner-1")
        self.assertEqual(delivery.envelope.payload["command_name"], "status")
        self.assertNotIn("sender-1", delivery.envelope.encode())
        self.assertNotIn("chat-1", delivery.envelope.encode())
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM telegram_owner_inbox").fetchone()[0], 1)

    def test_authorized_command_reaches_worker_delivery_and_is_acknowledged(self):
        event_id = self.gateway.receive(self.update(), webhook_secret=SECRET)

        deliveries = self.outbox.claim(limit=1)
        self.assertEqual(len(deliveries), 1)
        delivery = deliveries[0]
        self.assertEqual(delivery.envelope.event_id, event_id)
        self.assertEqual(
            delivery.envelope.event_type,
            "mobile.telegram.owner_command.accepted",
        )
        self.assertEqual(delivery.envelope.payload["command_name"], "status")
        self.assertEqual(delivery.envelope.payload["source"], "telegram")
        self.assertTrue(delivery.claim_token)

        acknowledged = self.outbox.acknowledge(
            event_id,
            delivery.claim_token,
        )
        self.assertTrue(acknowledged)
        self.assertEqual(self.outbox.get(event_id).status.value, "ACKNOWLEDGED")
        self.assertEqual(self.outbox.claim(limit=1), [])

    def test_duplicate_telegram_update_is_rejected_and_not_republished(self):
        event_id = self.gateway.receive(self.update(), webhook_secret=SECRET)
        with self.assertRaises(TelegramDuplicateUpdate):
            self.gateway.receive(self.update(), webhook_secret=SECRET)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM telegram_owner_inbox").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0], 1)
        self.assertIsNotNone(self.outbox.get(event_id))

    def test_department_shortcut_routes_to_target(self):
        event_id = self.gateway.receive(
            self.update(text="/to legal review draft contract"),
            webhook_secret=SECRET,
        )
        payload = self.outbox.get(event_id).envelope.payload
        self.assertEqual(payload["command_name"], "route_task")
        self.assertEqual(payload["target_department"], "legal")
        self.assertEqual(payload["arguments"], ["review", "draft", "contract"])

    def test_ceo_shortcut_routes_to_ceo(self):
        event_id = self.gateway.receive(
            self.update(text="/ceo assess this factory lead"),
            webhook_secret=SECRET,
        )
        payload = self.outbox.get(event_id).envelope.payload
        self.assertEqual(payload["target_department"], "ceo")
        self.assertEqual(payload["command_name"], "route_task")

    def test_unknown_command_is_rejected(self):
        with self.assertRaises(TelegramCommandDenied):
            self.gateway.receive(self.update(text="/shell execute"), webhook_secret=SECRET)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0], 0)

    def test_foundation_authorization_denial_stops_before_enqueue(self):
        self.gateway.authorizer = Authorizer(deny=True)
        with self.assertRaises(PermissionError):
            self.gateway.receive(self.update(), webhook_secret=SECRET)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0], 0)

    def test_document_is_staged_and_only_internal_reference_is_published(self):
        event_id = self.gateway.receive(
            self.update(text="", document_file_id="telegram-file-secret"),
            webhook_secret=SECRET,
        )
        payload = self.outbox.get(event_id).envelope.payload
        self.assertEqual(payload["command_name"], "file")
        self.assertEqual(payload["document_ref"], "doc-internal:100")
        self.assertNotIn("telegram-file-secret", self.outbox.get(event_id).envelope.encode())
        self.assertEqual(self.documents.calls, [(100, "principal:owner-1")])


    def test_pause_and_resume_are_marked_for_confirmation(self):
        event_id = self.gateway.receive(
            self.update(text="/pause"), webhook_secret=SECRET
        )
        payload = self.outbox.get(event_id).envelope.payload
        self.assertTrue(payload["requires_confirmation"])
        event_id = self.gateway.receive(
            self.update(update_id=101, text="/resume"), webhook_secret=SECRET
        )
        payload = self.outbox.get(event_id).envelope.payload
        self.assertTrue(payload["requires_confirmation"])

    def test_document_requires_secure_intake_port(self):
        self.gateway.document_intake = None
        with self.assertRaises(TelegramCommandDenied):
            self.gateway.receive(
                self.update(text="", document_file_id="telegram-file-secret"),
                webhook_secret=SECRET,
            )
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0], 0)

    def test_constructor_rejects_active_caller_transaction_before_schema_or_commit(self):
        self.db.execute("DROP TABLE telegram_owner_inbox")
        self.db.execute(
            "CREATE TABLE constructor_guard_sentinel(value TEXT NOT NULL)"
        )
        self.db.commit()
        self.db.execute("BEGIN")
        self.db.execute(
            "INSERT INTO constructor_guard_sentinel(value) VALUES ('preserve-me')"
        )

        with self.assertRaisesRegex(RuntimeError, "active caller transaction"):
            TelegramOwnerCommandGateway(
                authenticator=TelegramWebhookAuthenticator(SECRET),
                pairing=Pairing(self.principal),
                authorizer=self.authorizer,
                inbox_connection=self.db,
                outbox=self.outbox,
                document_intake=self.documents,
            )

        self.assertTrue(self.db.in_transaction)
        self.assertEqual(
            self.db.execute(
                "SELECT value FROM constructor_guard_sentinel"
            ).fetchone()[0],
            "preserve-me",
        )
        self.assertIsNone(
            self.db.execute(
                "SELECT 1 FROM sqlite_master "
                "WHERE type='table' AND name='telegram_owner_inbox'"
            ).fetchone()
        )
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
