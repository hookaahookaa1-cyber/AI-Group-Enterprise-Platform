"""FastAPI webhook route registrar for Telegram Owner text/voice messages.

The route is intentionally opt-in: the shared application factory must inject
and register a fully composed gateway before any webhook becomes reachable.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Mapping

from fastapi import FastAPI, HTTPException, Request

from group_operating_systems.mobile.telegram_gateway import TelegramWebhookDenied
from group_operating_systems.mobile.telegram_owner_messages import (
    TelegramDuplicateOwnerMessage,
    TelegramOwnerMessageDenied,
    TelegramOwnerMessageGateway,
    TelegramOwnerMessageUpdate,
)


TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH = "/api/v1/integrations/telegram/owner-messages/webhook"
MAX_WEBHOOK_BODY_BYTES = 65536


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _integer(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _telegram_message_update(payload: Mapping[str, Any]) -> TelegramOwnerMessageUpdate:
    update_id = _integer(payload.get("update_id"), "update_id")
    message = _mapping(payload.get("message"), "message")
    sender = _mapping(message.get("from"), "message.from")
    chat = _mapping(message.get("chat"), "message.chat")
    sender_id = _integer(sender.get("id"), "message.from.id")
    chat_id = _integer(chat.get("id"), "message.chat.id")

    text = message.get("text")
    if text is not None and not isinstance(text, str):
        raise ValueError("message.text must be a string")

    voice_value = message.get("voice")
    voice_file_id = None
    voice_mime_type = None
    voice_duration = None
    if voice_value is not None:
        voice = _mapping(voice_value, "message.voice")
        voice_file_id = voice.get("file_id")
        if not isinstance(voice_file_id, str) or not voice_file_id.strip():
            raise ValueError("message.voice.file_id is required")
        voice_mime_type = voice.get("mime_type")
        if voice_mime_type is not None and not isinstance(voice_mime_type, str):
            raise ValueError("message.voice.mime_type must be a string")
        voice_duration = _integer(voice.get("duration"), "message.voice.duration")

    return TelegramOwnerMessageUpdate(
        update_id=update_id,
        sender_id=str(sender_id),
        chat_id=str(chat_id),
        received_at=datetime.now(timezone.utc).isoformat(),
        text=text,
        voice_file_id=voice_file_id,
        voice_mime_type=voice_mime_type,
        voice_duration_seconds=voice_duration,
    )


async def _read_bounded_body(request: Request) -> bytes:
    """Read a webhook body incrementally and stop at the configured byte limit."""
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_WEBHOOK_BODY_BYTES:
            raise HTTPException(status_code=413, detail="Telegram webhook payload is too large")
        chunks.extend(chunk)
    return bytes(chunks)


def register_telegram_owner_message_webhook(
    app: FastAPI,
    gateway: TelegramOwnerMessageGateway,
    *,
    path: str = TELEGRAM_OWNER_MESSAGE_WEBHOOK_PATH,
) -> None:
    """Register the route only when the caller has composed the secure gateway."""

    if not isinstance(app, FastAPI):
        raise TypeError("app must be a FastAPI instance")
    if gateway is None:
        raise ValueError("a composed Telegram Owner message gateway is required")
    if not isinstance(path, str) or not path.startswith("/") or len(path) > 200:
        raise ValueError("path must be a bounded absolute route path")

    async def receive_telegram_owner_message(request: Request) -> dict[str, str]:
        body = await _read_bounded_body(request)
        try:
            payload = _mapping(json.loads(body), "webhook payload")
            update = _telegram_message_update(payload)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid Telegram message update") from exc

        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        try:
            event_id = gateway.receive(update, webhook_secret=secret)
        except TelegramWebhookDenied as exc:
            raise HTTPException(status_code=401, detail="Webhook authentication failed") from exc
        except TelegramDuplicateOwnerMessage:
            # Telegram retries are acknowledged to prevent an endless redelivery loop.
            return {"status": "duplicate"}
        except TelegramOwnerMessageDenied as exc:
            raise HTTPException(status_code=403, detail="Telegram message is not authorized") from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail="Telegram message is not authorized") from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail="Invalid Telegram message update") from exc

        return {"status": "accepted", "event_id": event_id}

    app.add_api_route(
        path,
        receive_telegram_owner_message,
        methods=["POST"],
        name="telegram_owner_message_webhook",
        include_in_schema=False,
    )
