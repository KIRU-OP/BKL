"""Text translation adapted from GojoRobot for Aera's async Pyrogram runtime.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
Uses Google's public web translation endpoint; availability is not guaranteed.
"""
import html

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"
LANGUAGE_CODES = {
    "af", "am", "ar", "az", "be", "bg", "bn", "bs", "ca", "ceb", "co",
    "cs", "cy", "da", "de", "el", "en", "eo", "es", "et", "eu", "fa",
    "fi", "fr", "fy", "ga", "gd", "gl", "gu", "ha", "haw", "hi", "hmn",
    "hr", "ht", "hu", "hy", "id", "ig", "is", "it", "iw", "ja", "jw",
    "ka", "kk", "km", "kn", "ko", "ku", "ky", "la", "lb", "lo", "lt",
    "lv", "mg", "mi", "mk", "ml", "mn", "mr", "ms", "mt", "my", "ne",
    "nl", "no", "ny", "pa", "pl", "ps", "pt", "ro", "ru", "sd", "si",
    "sk", "sl", "sm", "sn", "so", "sq", "sr", "st", "su", "sv", "sw",
    "ta", "te", "tg", "th", "tl", "tr", "uk", "ur", "uz", "vi", "xh",
    "yi", "yo", "zh", "zh-CN", "zh-TW", "zu",
}


def _translation_args(message: Message):
    parts = message.text.split(maxsplit=2)
    if len(parts) < 2:
        raise ValueError("Usage: /tr <target> or /tr <source>-<target> (reply to text)")

    language = parts[1].replace("_", "-").lower()
    if "-" in language:
        source, target = language.split("-", 1)
        if source not in LANGUAGE_CODES or target not in LANGUAGE_CODES:
            raise ValueError("Unknown language code. Example: /tr hi-en")
    else:
        source, target = "auto", language
        if target not in LANGUAGE_CODES:
            raise ValueError("Unknown target language code. Example: /tr en")

    text = parts[2].strip() if len(parts) > 2 else ""
    if not text and message.reply_to_message:
        replied = message.reply_to_message
        text = (replied.text or replied.caption or "").strip()
    if not text:
        raise ValueError("Provide text or reply to a text message.")
    if len(text) > 4500:
        raise ValueError("Please keep text under 4500 characters.")
    return source, target, text


@aera.on_message(filters.command(["tr", "tl"]))
async def translate_text(_, message: Message):
    try:
        source, target, original = _translation_args(message)
    except ValueError as exc:
        return await message.reply_text(str(exc))

    status = await message.reply_text("Translating…")
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.get(
                TRANSLATE_URL,
                params={
                    "client": "gtx",
                    "sl": source,
                    "tl": target,
                    "dt": "t",
                    "q": original,
                },
                headers={"User-Agent": "Mozilla/5.0 AeraBot/1.0"},
            )
            response.raise_for_status()
            payload = response.json()

        translated = "".join(
            segment[0] for segment in payload[0]
            if isinstance(segment, list) and segment and segment[0]
        ).strip()
        detected = payload[2] if len(payload) > 2 else source
        if not translated:
            return await status.edit_text("No translated text was returned.")

        await status.edit_text(
            f"<b>Translation</b> ({html.escape(str(detected))} → {html.escape(target)})\n\n"
            f"{html.escape(translated)}",
            parse_mode=ParseMode.HTML,
        )
    except (httpx.HTTPError, ValueError, TypeError, IndexError) as exc:
        await status.edit_text(f"Translation failed: {html.escape(str(exc)[:220])}")


__all__ = ["translate_text"]
