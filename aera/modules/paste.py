"""Async pastebin utility adapted from GojoRobot for Aera's Pyrogram runtime.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""
import html

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


PASTE_API = "https://nekobin.com/api/documents"
MAX_PASTE_CHARS = 30000


@aera.on_message(filters.command("paste"))
async def create_paste(_, message: Message):
    content = ""
    if len(message.command) > 1:
        content = message.text.split(None, 1)[1].strip()
    elif message.reply_to_message:
        replied = message.reply_to_message
        content = (replied.text or replied.caption or "").strip()

    if not content:
        return await message.reply_text(
            "Reply to a text message or use /paste <text>."
        )
    if len(content) > MAX_PASTE_CHARS:
        return await message.reply_text(
            f"Paste is too long. Maximum size is {MAX_PASTE_CHARS:,} characters."
        )

    status = await message.reply_text("Creating paste…")
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.post(
                PASTE_API,
                json={"content": content},
                headers={"User-Agent": "AeraBot/1.0"},
            )
            response.raise_for_status()
            payload = response.json()

        key = payload.get("result", {}).get("key") if isinstance(payload, dict) else None
        if not isinstance(key, str) or not key or len(key) > 100:
            return await status.edit_text(
                "Paste provider returned an invalid response. Please try again later."
            )

        url = f"https://nekobin.com/{key}"
        await status.edit_text(
            f'<b>Paste created:</b> <a href="{html.escape(url, quote=True)}">Open paste</a>',
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
        await status.edit_text(
            f"Paste creation failed: {html.escape(str(exc)[:220])}"
        )


__all__ = ["create_paste"]
