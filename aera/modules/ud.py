"""Urban Dictionary lookup adapted from GojoRobot for BKL's async Pyrogram runtime.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""
import html

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


@aera.on_message(filters.command("ud"))
async def urban_dictionary(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /ud <word or phrase>")

    term = message.text.split(None, 1)[1].strip()
    if not term or len(term) > 100:
        return await message.reply_text("Please provide a term under 100 characters.")

    status = await message.reply_text("Searching Urban Dictionary…")
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            response = await client.get(
                "https://api.urbandictionary.com/v0/define",
                params={"term": term},
            )
            response.raise_for_status()
            entries = response.json().get("list", [])

        if not entries:
            return await status.edit_text("No Urban Dictionary result found.")

        entry = entries[0]
        definition = html.escape(entry.get("definition", "No definition available."))
        example = html.escape(entry.get("example", ""))
        definition = definition.replace("\\n", "\n")[:2500]
        example = example.replace("\\n", "\n")[:700]
        result = f"<b>{html.escape(term)}</b>\n\n{definition}"
        if example:
            result += f"\n\n<i>Example:</i>\n{example}"
        await status.edit_text(result, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        await status.edit_text(f"Urban Dictionary lookup failed: {html.escape(str(exc)[:220])}")


__all__ = ["urban_dictionary"]
