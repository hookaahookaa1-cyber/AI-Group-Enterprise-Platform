"""HTTP adapter tests for the opt-in Telegram Owner message webhook."""

import asyncio
import sqlite3
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_group_platform.contracts import EventContractRegistry
from ai_group_platform.events import SQLiteEventOutbox
from group_foundation.models import Scope
from group_operating_systems.mobile.telegram_gateway import (
    TelegramPrincipal,
    TelegramWebhookAuthenticator,
)
from group_operating_systems.mobile.telegram_owner_messages import (
    TelegramOwnerMessageGateway,
    telegram_owner_message_event_contract,
)
from ai_group_api.telegram_webhook import (
    TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
    _read_bounded_body,
    register_telegram_owner_message_webhook,
)


SECRET = "s" * 48


class Pairing:
    def __init__(self, principal):
        self.principal = principal

    def resolve(self, *, sender_id, chat_id):
        if sender_id == "7001" and chat_id == "8001":
            return self.principal
        return None


class Authorizer:
    def authorize_message(self, principal, message):
        if principal.actor_ref != "principal:owner":
            raise PermissionError("denied")


class VoiceIntake:
    def __init__(self):
        self.calls = []

    def stage(self, update, *, principal):
        self.calls.append(update.update_id)
        return f"audio-internal:{update.update_id}"


class TelegramWebhookRouteTests(unittest.TestCase):
    def setUp(self):
        # TestClient serves requests on its own thread; the in-memory test DB is shared deliberately.
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.outbox = SQLiteEventOutbox(self.db)
        self.principal = TelegramPrincipal(
            actor_ref="principal:owner",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.voice_intake = VoiceIntake()
        registry = EventContractRegistry()
        registry.register(telegram_owner_message_event_contract())
        self.gateway = TelegramOwnerMessageGateway(
            authenticator=TelegramWebhookAuthenticator(SECRET),
            pairing=Pairing(self.principal),
            authorizer=Authorizer(),
            voice_intake=self.voice_intake,
            inbox_connection=self.db,
            outbox=self.outbox,
            contract_registry=registry,
        )
        app = FastAPI()
        register_telegram_owner_message_webhook(app, self.gateway)
        self.client = TestClient(app)

    def tearDown(self):
        self.db.close()

    def headers(self):
        return {"X-Telegram-Bot-Api-Secret-Token": SECRET}

    def text_payload(self, update_id=10):
        return {
            "update_id": update_id,
            "message": {
                "from": {"id": 7001},
                "chat": {"id": 8001, "type": "private"},
                "text": "راجع آخر تقرير وقولي رأيك",
            },
        }

    def voice_payload(self, update_id=11):
        return {
            "update_id": update_id,
            "message": {
                "from": {"id": 7001},
                "chat": {"id": 8001, "type": "private"},
                "voice": {
                    "file_id": "telegram-private-file-id",
                    "mime_type": "audio/ogg",
                    "duration": 25,
                },
            },
        }

    def test_plain_text_webhook_is_accepted_and_published(self):
        response = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json=self.text_payload(),
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "accepted")
        delivery = self.outbox.get(response.json()["event_id"])
        self.assertEqual(delivery.envelope.payload["text"], "راجع آخر تقرير وقولي رأيك")

    def test_voice_webhook_uses_secure_intake_and_never_publishes_telegram_file_id(self):
        response = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json=self.voice_payload(),
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 200)
        delivery = self.outbox.get(response.json()["event_id"])
        encoded = delivery.envelope.encode()
        self.assertIn("audio-internal:11", encoded)
        self.assertNotIn("telegram-private-file-id", encoded)
        self.assertEqual(self.voice_intake.calls, [11])

    def test_missing_or_invalid_webhook_secret_is_unauthorized(self):
        response = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json=self.text_payload(),
        )
        self.assertEqual(response.status_code, 401)

    def test_duplicate_webhook_update_is_acknowledged_without_republishing(self):
        first = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json=self.voice_payload(),
            headers=self.headers(),
        )
        second = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json=self.voice_payload(),
            headers=self.headers(),
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), {"status": "duplicate"})
        self.assertEqual(self.voice_intake.calls, [11])
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM platform_event_outbox").fetchone()[0],
            1,
        )

    def test_invalid_or_unsupported_update_is_rejected(self):
        response = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            json={"update_id": 12, "message": {"from": {"id": 7001}, "chat": {"id": 8001}, "photo": []}},
            headers=self.headers(),
        )
        self.assertEqual(response.status_code, 422)

    def test_oversized_webhook_body_is_rejected(self):
        response = self.client.post(
            TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
            content=b" " * 65537,
            headers={**self.headers(), "Content-Type": "application/json"},
        )
        self.assertEqual(response.status_code, 413)


    def test_bounded_body_reader_stops_consuming_chunks_at_limit(self):
        class ChunkedRequest:
            def __init__(self):
                self.consumed = 0

            async def stream(self):
                self.consumed += 1
                yield b"a" * 60000
                self.consumed += 1
                yield b"b" * 5536
                self.consumed += 1
                yield b"must-not-be-read"

        request = ChunkedRequest()
        body = asyncio.run(_read_bounded_body(request))
        self.assertEqual(len(body), 65536)
        self.assertEqual(request.consumed, 2)

    def test_bounded_body_reader_rejects_before_consuming_later_chunks(self):
        from fastapi import HTTPException

        class ChunkedRequest:
            def __init__(self):
                self.consumed = 0

            async def stream(self):
                self.consumed += 1
                yield b"a" * 60000
                self.consumed += 1
                yield b"b" * 6000
                self.consumed += 1
                yield b"must-not-be-read"

        request = ChunkedRequest()
        with self.assertRaises(HTTPException) as caught:
            asyncio.run(_read_bounded_body(request))
        self.assertEqual(caught.exception.status_code, 413)
        self.assertEqual(request.consumed, 2)

    def test_webhook_route_is_not_exposed_in_openapi(self):
        schema = self.client.get("/openapi.json")
        self.assertEqual(schema.status_code, 200)
        self.assertNotIn(TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH, schema.json()["paths"])


if __name__ == "__main__":
    unittest.main()
