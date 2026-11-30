"""Wikipedia lookup adapted from GojoRobot for BKL's async Pyrogram runtime.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""
import html
from urllib.parse import quote

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"


@aera.on_message(filters.command("wiki"))
async def wikipedia_lookup(_, message: Message):
    query = ""
    if len(message.command) > 1:
        query = message.text.split(None, 1)[1].strip()
    elif message.reply_to_message:
        replied = message.reply_to_message
        query = (replied.text or replied.caption or "").strip()

    if not query:
        return await message.reply_text(
            "Usage: /wiki <search query> (or reply to a text message with /wiki)"
        )
    if len(query) > 180:
        return await message.reply_text("Please keep the search query under 180 characters.")

    status = await message.reply_text("Searching Wikipedia…")
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": 1,
        "prop": "extracts",
        "exintro": 1,
        "explaintext": 1,
        "exchars": 2800,
        "format": "json",
    }
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            response = await client.get(WIKIPEDIA_API, params=params)
            response.raise_for_status()
            payload = response.json()

        pages = payload.get("query", {}).get("pages", {})
        if not pages:
            return await status.edit_text("No Wikipedia result found. Try a different search.")

        page = next(iter(pages.values()))
        title = page.get("title", "Wikipedia result")
        extract = (page.get("extract") or "").strip()
        if not extract:
            return await status.edit_text("Wikipedia returned an empty summary for this result.")

        safe_title = html.escape(title)
        safe_extract = html.escape(extract)
        page_url = "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))
        result = (
            f"<b>{safe_title}</b>\n\n{safe_extract}\n\n"
            f'<a href="{page_url}">Read more on Wikipedia</a>'
        )
        await status.edit_text(result, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        await status.edit_text(f"Wikipedia lookup failed: {html.escape(str(exc)[:250])}")


__all__ = ["wikipedia_lookup"]
