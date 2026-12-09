"""Focused tests for the isolated Telegram Bot API outbound adapter."""
import io
import json
import urllib.error
import unittest
from unittest.mock import patch

from group_operating_systems.mobile.telegram_bot_api import (
    TelegramBotApiClient,
    TelegramBotApiProtocolError,
    TelegramBotApiRejected,
    TelegramBotApiTransportError,
    UrllibTelegramJsonHttpTransport,
)


TOKEN = "123456:FAKE_TEST_TOKEN_NOT_FOR_USE"


class FakeTransport:
    def __init__(self, response=None, error=None):
        self.response = response or {
            "ok": True,
            "result": {
                "message_id": 17,
                "date": 1796832000,
                "chat": {"id": 987654},
                "text": "Hello",
            },
        }
        self.error = error
        self.calls = []

    def post_json(self, url, body, *, timeout_seconds):
        self.calls.append((url, dict(body), timeout_seconds))
        if self.error:
            raise self.error
        return self.response


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None
        self.timeout = None

    def open(self, request, *, timeout):
        self.request = request
        self.timeout = timeout
        if self.error:
            raise self.error
        return self.response


class TelegramBotApiClientTests(unittest.TestCase):
    def test_send_message_translates_request_and_parses_response(self):
        transport = FakeTransport()
        client = TelegramBotApiClient(bot_token=TOKEN, transport=transport)

        sent = client.send_message(
            chat_id="987654",
            text="Hello",
            parse_mode="HTML",
            disable_notification=True,
        )

        self.assertEqual(sent.chat_id, "987654")
        self.assertEqual(sent.message_id, 17)
        self.assertEqual(sent.text, "Hello")
        url, body, timeout = transport.calls[0]
        self.assertTrue(url.endswith("/bot" + TOKEN + "/sendMessage"))
        self.assertEqual(body, {
            "chat_id": "987654",
            "text": "Hello",
            "disable_notification": True,
            "parse_mode": "HTML",
        })
        self.assertEqual(timeout, 10.0)

    def test_token_is_redacted_from_client_repr(self):
        client = TelegramBotApiClient(bot_token=TOKEN, transport=FakeTransport())
        self.assertNotIn(TOKEN, repr(client))
        self.assertIn("[REDACTED]", repr(client))

    def test_invalid_message_is_rejected_before_transport(self):
        transport = FakeTransport()
        client = TelegramBotApiClient(bot_token=TOKEN, transport=transport)

        with self.assertRaises(ValueError):
            client.send_message(chat_id="", text="Hello")
        with self.assertRaises(ValueError):
            client.send_message(chat_id="1", text="x" * 4097)
        with self.assertRaises(ValueError):
            client.send_message(chat_id="1", text="Hello", parse_mode="Markdown")
        self.assertEqual(transport.calls, [])

    def test_telegram_rejection_preserves_retry_after_without_token_leak(self):
        transport = FakeTransport(response={
            "ok": False,
            "error_code": 429,
            "description": "Too Many Requests",
            "parameters": {"retry_after": 4},
        })
        client = TelegramBotApiClient(bot_token=TOKEN, transport=transport)

        with self.assertRaises(TelegramBotApiRejected) as caught:
            client.send_message(chat_id="1", text="Hello")
        self.assertEqual(caught.exception.error_code, 429)
        self.assertEqual(caught.exception.retry_after_seconds, 4)
        self.assertNotIn(TOKEN, str(caught.exception))

    def test_transport_failure_does_not_leak_token_bearing_exception(self):
        transport = FakeTransport(error=RuntimeError("failed URL contained " + TOKEN))
        client = TelegramBotApiClient(bot_token=TOKEN, transport=transport)

        with self.assertRaises(TelegramBotApiTransportError) as caught:
            client.send_message(chat_id="1", text="Hello")
        self.assertNotIn(TOKEN, str(caught.exception))

    def test_malformed_success_response_is_rejected(self):
        transport = FakeTransport(response={"ok": True, "result": []})
        client = TelegramBotApiClient(bot_token=TOKEN, transport=transport)

        with self.assertRaises(TelegramBotApiProtocolError):
            client.send_message(chat_id="1", text="Hello")

    def test_constructor_requires_https_and_injected_transport(self):
        with self.assertRaises(ValueError):
            TelegramBotApiClient(
                bot_token=TOKEN,
                transport=FakeTransport(),
                api_base_url="http://example.invalid",
            )
        with self.assertRaises(TypeError):
            TelegramBotApiClient(bot_token=TOKEN, transport=object())
        with self.assertRaises(ValueError):
            TelegramBotApiClient(
                bot_token=TOKEN,
                transport=FakeTransport(),
                api_base_url="https://attacker.example",
            )
        with self.assertRaises(ValueError):
            TelegramBotApiClient(
                bot_token=TOKEN,
                transport=FakeTransport(),
                api_base_url="https://api.telegram.org:8443",
            )
        with self.assertRaises(ValueError):
            TelegramBotApiClient(bot_token="123:token/extra", transport=FakeTransport())


class UrllibTelegramJsonHttpTransportTests(unittest.TestCase):
    def test_posts_json_over_https_and_decodes_success_response(self):
        payload = {
            "ok": True,
            "result": {
                "message_id": 21,
                "date": 1796832000,
                "chat": {"id": 987654},
                "text": "Hello",
            },
        }
        response = unittest.mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps(payload).encode("utf-8")

        opener = FakeOpener(response=response)
        with patch(
            "group_operating_systems.mobile.telegram_bot_api.urllib.request.build_opener",
            return_value=opener,
        ) as build_opener:
            result = UrllibTelegramJsonHttpTransport().post_json(
                "https://api.telegram.org/botFAKE/sendMessage",
                {"chat_id": "987654", "text": "Hello"},
                timeout_seconds=3.5,
            )

        self.assertEqual(result, payload)
        request = opener.request
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(json.loads(request.data.decode("utf-8")), {
            "chat_id": "987654",
            "text": "Hello",
        })
        self.assertEqual(opener.timeout, 3.5)
        self.assertEqual(type(build_opener.call_args.args[0]).__name__, "_NoRedirectHandler")

    def test_rejects_oversized_success_response_before_json_decode(self):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"x" * (
            UrllibTelegramJsonHttpTransport.MAX_RESPONSE_BYTES + 1
        )

        opener = FakeOpener(response=response)
        with patch(
            "group_operating_systems.mobile.telegram_bot_api.urllib.request.build_opener",
            return_value=opener,
        ):
            with self.assertRaises(TelegramBotApiProtocolError):
                UrllibTelegramJsonHttpTransport().post_json(
                    "https://api.telegram.org/botFAKE/sendMessage",
                    {"chat_id": "1", "text": "Hello"},
                    timeout_seconds=2,
                )

        response.read.assert_called_once_with(
            UrllibTelegramJsonHttpTransport.MAX_RESPONSE_BYTES + 1
        )

    def test_decodes_telegram_json_from_http_error_for_rate_limit_handling(self):
        payload = {
            "ok": False,
            "error_code": 429,
            "description": "Too Many Requests",
            "parameters": {"retry_after": 6},
        }
        error = urllib.error.HTTPError(
            "https://api.telegram.org/botFAKE/sendMessage",
            429,
            "Too Many Requests",
            {},
            io.BytesIO(json.dumps(payload).encode("utf-8")),
        )
        opener = FakeOpener(error=error)
        with patch(
            "group_operating_systems.mobile.telegram_bot_api.urllib.request.build_opener",
            return_value=opener,
        ):
            result = UrllibTelegramJsonHttpTransport().post_json(
                "https://api.telegram.org/botFAKE/sendMessage",
                {"chat_id": "1", "text": "Hello"},
                timeout_seconds=2,
            )
        self.assertEqual(result["error_code"], 429)
        self.assertEqual(result["parameters"]["retry_after"], 6)


    def test_redirect_is_rejected_without_following_external_location(self):
        error = urllib.error.HTTPError(
            "https://api.telegram.org/botSECRET/sendMessage",
            302,
            "Found",
            {"Location": "https://attacker.example/collect"},
            io.BytesIO(b'{"ok":true}'),
        )
        opener = FakeOpener(error=error)
        with patch(
            "group_operating_systems.mobile.telegram_bot_api.urllib.request.build_opener",
            return_value=opener,
        ) as build_opener:
            with self.assertRaises(TelegramBotApiProtocolError) as caught:
                UrllibTelegramJsonHttpTransport().post_json(
                    "https://api.telegram.org/botSECRET/sendMessage",
                    {"chat_id": "1", "text": "Hello"},
                    timeout_seconds=2,
                )
        self.assertIn("redirects are not supported", str(caught.exception))
        self.assertEqual(type(build_opener.call_args.args[0]).__name__, "_NoRedirectHandler")

    def test_transport_failure_is_sanitized(self):
        opener = FakeOpener(
            error=urllib.error.URLError("failed https://api.telegram.org/botSECRET")
        )
        with patch(
            "group_operating_systems.mobile.telegram_bot_api.urllib.request.build_opener",
            return_value=opener,
        ):
            with self.assertRaises(TelegramBotApiTransportError) as caught:
                UrllibTelegramJsonHttpTransport().post_json(
                    "https://api.telegram.org/botSECRET/sendMessage",
                    {"chat_id": "1", "text": "Hello"},
                    timeout_seconds=2,
                )
        self.assertNotIn("botSECRET", str(caught.exception))



if __name__ == "__main__":
    unittest.main()
