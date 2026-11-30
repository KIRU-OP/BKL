"""User-facing TTS command backed by Aera's shared voice engine."""
import os
import shutil
from pyrogram import filters
from aera import aera, LOGGER
from aera.ai import make_voice
from aera.database.aera import speech_logs

MAX_TEXT_LENGTH = 3000

@aera.on_message(filters.command(["tts", "speak"]))
async def text_to_speech(_, message):
    source = message.reply_to_message
    text = (source.text or source.caption or "") if source else ""
    if len(message.command) > 1 and not source:
        text = message.text.split(None, 1)[1].strip()
    if not text.strip():
        return await message.reply_text("Text bhejo ya kisi text message par reply karke /tts likho.")
    text = text.strip()
    if len(text) > MAX_TEXT_LENGTH:
        return await message.reply_text(f"Text {MAX_TEXT_LENGTH} characters se chhota rakho.")
    status = await message.reply_text("Audio tayyar ho raha hai…")
    path = None
    try:
        path = await make_voice(text)
        await aera.send_audio(
            chat_id=message.chat.id, audio=path, title=text[:64],
            performer="Aera TTS", reply_to_message_id=message.id,
        )
        if message.from_user:
            await speech_logs.insert_one({
                "user_id": message.from_user.id, "chat_id": message.chat.id,
                "status": "tts_success", "text_length": len(text),
            })
        await status.delete()
    except Exception:
        LOGGER.exception("Aera TTS command failed")
        await status.edit_text("Text-to-Speech abhi kaam nahi kar raha. TTS backend aur configuration check karo.")
    finally:
        if path:
            shutil.rmtree(os.path.dirname(path), ignore_errors=True)

__all__ = ["text_to_speech"]