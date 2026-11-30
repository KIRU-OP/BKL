"""Telegram voice/audio transcription using an OpenAI-compatible Whisper API.

Configure STT_API_URL (required), STT_MODEL (optional), and STT_API_KEY
(optional) in the environment. The endpoint must accept multipart/form-data
with the standard OpenAI /v1/audio/transcriptions fields.
"""
import logging
import os
import shutil
import tempfile
import time
from datetime import datetime, timezone

import httpx
from pyrogram import Client, filters
from pyrogram.enums import ChatAction
from pyrogram.types import Message

from aera import LOGGER, aera
from aera.database.aera import speech_logs

STT_API_URL = os.getenv("STT_API_URL", "").strip()
STT_API_KEY = os.getenv("STT_API_KEY", "").strip()
STT_MODEL = os.getenv("STT_MODEL", "whisper-1").strip() or "whisper-1"
STT_LANGUAGE = os.getenv("STT_LANGUAGE", "").strip()


def _bounded_int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        value = default
    return max(minimum, min(value, maximum))


STT_MAX_FILE_MB = _bounded_int_env("STT_MAX_FILE_MB", 20, 1, 100)
STT_TIMEOUT = _bounded_int_env("STT_TIMEOUT", 180, 15, 600)
_user_last_request = {}
COOLDOWN_SECONDS = 8


def _audio_message(message: Message):
    if not message:
        return None
    media = message.voice or message.audio or message.document
    if not media:
        return None
    mime = getattr(media, "mime_type", "") or ""
    if message.voice or message.audio or mime.startswith("audio/"):
        return message
    return None


async def _transcribe(path: str, filename: str, mime_type: str) -> str:
    if not STT_API_URL:
        raise RuntimeError(
            "STT_API_URL is not configured. Set it to your Whisper-compatible "
            "/v1/audio/transcriptions endpoint."
        )

    headers = {}
    if STT_API_KEY:
        headers["Authorization"] = f"Bearer {STT_API_KEY}"

    data = {"model": STT_MODEL}
    if STT_LANGUAGE:
        data["language"] = STT_LANGUAGE

    timeout = httpx.Timeout(STT_TIMEOUT, connect=10.0)
    async with httpx.AsyncClient(timeout=timeout) as session:
        with open(path, "rb") as audio_file:
            response = await session.post(
                STT_API_URL,
                headers=headers,
                data=data,
                files={"file": (filename, audio_file, mime_type or "application/octet-stream")},
            )
        response.raise_for_status()
        payload = response.json()

    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("Transcription provider returned no transcript.")
    return text.strip()


@aera.on_message(filters.command(["transcribe", "stt"]))
async def transcribe_command(client: Client, message: Message):
    if not message.from_user:
        return

    target = _audio_message(message.reply_to_message) or _audio_message(message)
    if not target:
        return await message.reply_text(
            "Kisi voice note/audio par reply karke /transcribe bhejo."
        )

    now = time.monotonic()
    last = _user_last_request.get(message.from_user.id, 0)
    if now - last < COOLDOWN_SECONDS:
        return await message.reply_text("Thoda ruk kar dobara try karo.")
    _user_last_request[message.from_user.id] = now

    media = target.voice or target.audio or target.document
    size = getattr(media, "file_size", 0) or 0
    if size > STT_MAX_FILE_MB * 1024 * 1024:
        return await message.reply_text(
            f"Audio {STT_MAX_FILE_MB} MB se chhota hona chahiye."
        )

    status = await message.reply_text("Audio sun rahi hoon, text bana rahi hoon…")
    folder = tempfile.mkdtemp(prefix="aera_stt_")
    try:
        await client.send_chat_action(message.chat.id, ChatAction.TYPING)
        downloaded = await client.download_media(target, file_name=folder + "/")
        if not downloaded or not os.path.isfile(downloaded):
            raise RuntimeError("Telegram audio download failed.")

        filename = os.path.basename(downloaded)
        mime_type = getattr(media, "mime_type", "") or ""
        transcript = await _transcribe(downloaded, filename, mime_type)
        await speech_logs.insert_one({
            "user_id": message.from_user.id,
            "chat_id": message.chat.id,
            "source_message_id": target.id,
            "file_name": filename[:255],
            "model": STT_MODEL,
            "language": STT_LANGUAGE or None,
            "status": "success",
            "transcript_length": len(transcript),
            "created_at": datetime.now(timezone.utc),
        })
        await status.edit_text(
            "📝 **Transcription:**\n\n" + transcript,
            disable_web_page_preview=True,
        )
    except httpx.HTTPStatusError as error:
        LOGGER.error(
            "STT provider HTTP %s: %s",
            error.response.status_code,
            error.response.text[:500],
        )
        await status.edit_text(
            f"Transcription service error (HTTP {error.response.status_code}). "
            "STT endpoint/API key check karo."
        )
    except Exception as error:
        LOGGER.exception("Speech-to-text failed: %s", error)
        detail = str(error)
        if "STT_API_URL is not configured" in detail:
            await status.edit_text(
                "Speech-to-Text abhi configure nahi hai. STT_API_URL set karna hoga."
            )
        else:
            await status.edit_text("Audio ka text nahi ban paya. Thodi der baad try karo.")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
