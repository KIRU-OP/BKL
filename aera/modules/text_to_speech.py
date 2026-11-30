"""Text-to-speech for Aera using the configured Bolo or Edge TTS backend.

Bolo is preferred when TTS_BACKEND=bolo. Edge TTS is used as an optional
fallback. No voice cloning or identity imitation is provided.
"""
import logging
import os
import tempfile

import httpx
from pyrogram import filters
from aera import aera
from aera.database.aera import speech_logs

LOGGER = logging.getLogger(__name__)
TTS_BACKEND = os.getenv("TTS_BACKEND", "edge").strip().lower()
TTS_API_URL = os.getenv("TTS_API_URL", "http://127.0.0.1:8000/v1/audio/speech").strip()
TTS_MODEL = os.getenv("TTS_MODEL", "syspin-hi-female").strip()
TTS_MODEL_VOICE = os.getenv("TTS_MODEL_VOICE", "").strip()
TTS_FALLBACK = os.getenv("TTS_FALLBACK", "edge").strip().lower()
TTS_EDGE_VOICE = os.getenv("TTS_EDGE_VOICE", "hi-IN-SwaraNeural").strip()
TTS_TIMEOUT = max(15, int(os.getenv("TTS_TIMEOUT", "120")))
MAX_TEXT_LENGTH = 3000

async def _bolo_tts(text: str, path: str):
    payload = {"model": TTS_MODEL, "input": text, "response_format": "mp3"}
    if TTS_MODEL_VOICE:
        payload["voice"] = TTS_MODEL_VOICE
    async with httpx.AsyncClient(timeout=httpx.Timeout(TTS_TIMEOUT, connect=10)) as client:
        response = await client.post(TTS_API_URL, json=payload)
        response.raise_for_status()
        if not response.content:
            raise RuntimeError("TTS provider returned an empty audio file.")
        with open(path, "wb") as output:
            output.write(response.content)

async def _edge_tts(text: str, path: str):
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError("edge-tts is not installed.") from exc
    await edge_tts.Communicate(text, TTS_EDGE_VOICE).save(path)

@aera.on_message(filters.command(["tts", "speak"]))
async def text_to_speech(_, message):
    source = message.reply_to_message
    text = (source.text or source.caption or "") if source else ""
    if len(message.command) > 1:
        supplied = message.text.split(None, 1)[1].strip()
        if not source:
            text = supplied
    if not text.strip():
        return await message.reply_text("Text bhejo ya kisi text message par reply karke /tts likho.")
    text = text.strip()
    if len(text) > MAX_TEXT_LENGTH:
        return await message.reply_text(f"Text {MAX_TEXT_LENGTH} characters se chhota rakho.")

    status = await message.reply_text("Audio tayyar ho raha hai…")
    path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="aera_tts_", suffix=".mp3", delete=False) as tmp:
            path = tmp.name
        used_backend = TTS_BACKEND
        if TTS_BACKEND == "bolo":
            try:
                await _bolo_tts(text, path)
            except Exception as exc:
                if TTS_FALLBACK != "edge":
                    raise
                LOGGER.warning("Bolo TTS unavailable; using Edge fallback: %s", exc)
                await _edge_tts(text, path)
                used_backend = "edge-fallback"
        else:
            await _edge_tts(text, path)
            used_backend = "edge"
        await aera.send_audio(
            chat_id=message.chat.id, audio=path, title=text[:64],
            performer="Aera TTS", reply_to_message_id=message.id,
        )
        if message.from_user:
            await speech_logs.insert_one({
                "user_id": message.from_user.id, "chat_id": message.chat.id,
                "status": "tts_success", "backend": used_backend,
                "text_length": len(text),
            })
        await status.delete()
    except Exception as exc:
        LOGGER.exception("Aera TTS failed: %s", exc)
        await status.edit_text("Text-to-Speech abhi kaam nahi kar raha. TTS backend aur configuration check karo.")
    finally:
        if path and os.path.exists(path):
            os.remove(path)

__all__ = ["text_to_speech"]