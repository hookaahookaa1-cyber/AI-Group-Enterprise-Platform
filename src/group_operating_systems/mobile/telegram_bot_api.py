"""Provider-specific Telegram Bot API outbound wire adapter.

This module translates a deliberately small set of outbound message operations
into Telegram Bot API requests. It does not own notification policy, recipient
resolution, identity, authorization, delivery scheduling, or retry orchestration.
Network I/O is supplied through an injected transport; importing this module
never contacts Telegram and requires no bot token.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from dataclasses import dataclass
from typing import Mapping, Protocol


class TelegramBotApiError(RuntimeError):
    """Base error for Telegram Bot API adapter failures."""


class TelegramBotApiTransportError(TelegramBotApiError):
    """The injected HTTP transport failed before a valid API response arrived."""


class TelegramBotApiRejected(TelegramBotApiError):
    """Telegram returned ok=false for a syntactically valid API request."""

    def __init__(
        self,
        message: str,
        *,
        error_code: int | None = None,
        retry_after_seconds: int | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.retry_after_seconds = retry_after_seconds


class TelegramBotApiProtocolError(TelegramBotApiError):
    """Telegram or the transport returned a response outside the expected shape."""


class TelegramJsonHttpTransport(Protocol):
    def post_json(
        self,
        url: str,
        body: Mapping[str, object],
        *,
        timeout_seconds: float,
    ) -> Mapping[str, object]:
        """POST JSON and return the decoded JSON object; do not log URL or body."""
        ...


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent token-bearing Bot API URLs from being forwarded by redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class UrllibTelegramJsonHttpTransport:
    """Standard-library HTTPS JSON transport for the Telegram Bot API.

    Instantiation is inert. A network request occurs only when post_json is
    explicitly called. HTTP error responses are decoded as JSON too, allowing
    the API client to preserve Telegram's error_code and retry_after fields.
    """

    USER_AGENT = "AI-Group-Platform-Telegram-Adapter/1.0"
    MAX_RESPONSE_BYTES = 65536

    def post_json(
        self,
        url: str,
        body: Mapping[str, object],
        *,
        timeout_seconds: float,
    ) -> Mapping[str, object]:
        request = urllib.request.Request(
            url,
            data=json.dumps(dict(body), separators=(",", ":")).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": self.USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.build_opener(_NoRedirectHandler()).open(
                request, timeout=timeout_seconds
            ) as response:
                raw_body = response.read(self.MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as error:
            if 300 <= error.code < 400:
                raise TelegramBotApiProtocolError(
                    "Telegram Bot API redirects are not supported"
                ) from None
            try:
                raw_body = error.read(self.MAX_RESPONSE_BYTES + 1)
            except Exception:
                raise TelegramBotApiTransportError(
                    "Telegram Bot API returned an unreadable HTTP error response"
                ) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            # Do not expose urllib exceptions: they may include the token URL.
            raise TelegramBotApiTransportError(
                "Telegram Bot API HTTPS request failed"
            ) from None

        if len(raw_body) > self.MAX_RESPONSE_BYTES:
            raise TelegramBotApiProtocolError(
                "Telegram Bot API response exceeded the supported size limit"
            )

        try:
            decoded = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise TelegramBotApiProtocolError(
                "Telegram Bot API returned a non-JSON response"
            ) from None
        if not isinstance(decoded, Mapping):
            raise TelegramBotApiProtocolError(
                "Telegram Bot API returned a non-object JSON response"
            )
        return decoded


@dataclass(frozen=True, slots=True)
class TelegramSentMessage:
    chat_id: str
    message_id: int
    date: int
    text: str


class TelegramBotApiClient:
    """Small, secret-safe client for approved outbound text-message operations.

    The bot token is injected at construction time and is never included in repr
    or adapter-generated exception messages. The caller remains responsible for
    obtaining it from an approved secret store when real activation is authorized.
    """

    MAX_TEXT_LENGTH = 4096
    ALLOWED_PARSE_MODES = frozenset({"HTML", "MarkdownV2"})

    def __init__(
        self,
        *,
        bot_token: str,
        transport: TelegramJsonHttpTransport,
        api_base_url: str = "https://api.telegram.org",
        timeout_seconds: float = 10.0,
    ) -> None:
        if not isinstance(bot_token, str) or not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", bot_token.strip()):
            raise ValueError("A valid Telegram bot token is required when constructing the client")
        if not callable(getattr(transport, "post_json", None)):
            raise TypeError("An injected Telegram JSON HTTP transport is required")
        parsed_api_base = urlsplit(api_base_url) if isinstance(api_base_url, str) else None
        if (
            parsed_api_base is None
            or parsed_api_base.scheme != "https"
            or parsed_api_base.hostname != "api.telegram.org"
            or parsed_api_base.username is not None
            or parsed_api_base.password is not None
            or parsed_api_base.port is not None
            or parsed_api_base.path not in ("", "/")
            or parsed_api_base.query
            or parsed_api_base.fragment
        ):
            raise ValueError("Telegram API base URL must be the official HTTPS API host")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)):
            raise ValueError("timeout_seconds must be a positive number")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be a positive number")
        self.__bot_token = bot_token.strip()
        self._transport = transport
        self._api_base_url = api_base_url.rstrip("/")
        self._timeout_seconds = float(timeout_seconds)

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(bot_token=[REDACTED], "
            f"transport={type(self._transport).__name__}, "
            f"timeout_seconds={self._timeout_seconds!r})"
        )

    def send_message(
        self,
        *,
        chat_id: str,
        text: str,
        parse_mode: str | None = None,
        disable_notification: bool = False,
    ) -> TelegramSentMessage:
        """Send plain text or explicitly selected HTML/MarkdownV2 text.

        This method intentionally does not expose arbitrary reply_markup/buttons:
        approval or action controls require a separate, governed interaction design.
        """
        if not isinstance(chat_id, str) or not chat_id.strip():
            raise ValueError("chat_id is required")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("message text is required")
        if len(text) > self.MAX_TEXT_LENGTH:
            raise ValueError("Telegram message text exceeds the 4096-character limit")
        if parse_mode is not None and parse_mode not in self.ALLOWED_PARSE_MODES:
            raise ValueError("parse_mode must be HTML, MarkdownV2, or None")
        if not isinstance(disable_notification, bool):
            raise ValueError("disable_notification must be a boolean")

        body: dict[str, object] = {
            "chat_id": chat_id.strip(),
            "text": text,
            "disable_notification": disable_notification,
        }
        if parse_mode is not None:
            body["parse_mode"] = parse_mode

        response = self._post("sendMessage", body)
        result = response.get("result")
        if not isinstance(result, Mapping):
            raise TelegramBotApiProtocolError("Telegram sendMessage response has no result object")

        returned_chat = result.get("chat")
        if not isinstance(returned_chat, Mapping):
            raise TelegramBotApiProtocolError("Telegram sendMessage response has no chat object")
        returned_chat_id = returned_chat.get("id")
        message_id = result.get("message_id")
        sent_date = result.get("date")
        returned_text = result.get("text", text)
        if (
            isinstance(returned_chat_id, bool)
            or not isinstance(returned_chat_id, (str, int))
            or isinstance(message_id, bool)
            or not isinstance(message_id, int)
            or isinstance(sent_date, bool)
            or not isinstance(sent_date, int)
            or not isinstance(returned_text, str)
        ):
            raise TelegramBotApiProtocolError("Telegram sendMessage response fields are invalid")
        return TelegramSentMessage(
            chat_id=str(returned_chat_id),
            message_id=message_id,
            date=sent_date,
            text=returned_text,
        )

    def _post(self, method: str, body: Mapping[str, object]) -> Mapping[str, object]:
        url = f"{self._api_base_url}/bot{self.__bot_token}/{method}"
        try:
            response = self._transport.post_json(
                url,
                body,
                timeout_seconds=self._timeout_seconds,
            )
        except Exception:
            # Do not propagate transport exceptions that may embed the token URL.
            raise TelegramBotApiTransportError("Telegram Bot API transport failed") from None

        if not isinstance(response, Mapping):
            raise TelegramBotApiProtocolError("Telegram Bot API returned a non-object response")
        if response.get("ok") is True:
            return response
        if response.get("ok") is not False:
            raise TelegramBotApiProtocolError("Telegram Bot API response is missing a boolean ok field")

        error_code = response.get("error_code")
        if isinstance(error_code, bool) or not isinstance(error_code, int):
            error_code = None
        parameters = response.get("parameters")
        retry_after = parameters.get("retry_after") if isinstance(parameters, Mapping) else None
        if isinstance(retry_after, bool) or not isinstance(retry_after, int) or retry_after < 0:
            retry_after = None

        description = response.get("description")
        if not isinstance(description, str) or not description.strip():
            description = "Telegram rejected the request"
        # A defensive redaction in case a provider or intermediary echoes a URL.
        description = description.replace(self.__bot_token, "[REDACTED]")[:300]
        raise TelegramBotApiRejected(
            description,
            error_code=error_code,
            retry_after_seconds=retry_after,
        )
