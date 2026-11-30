"""Safe, bounded Google Custom Search API integration for Aera."""
import html
from urllib.parse import urlparse

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from config import GOOGLE_API_KEY, GOOGLE_CSE_ID
from aera import aera


GOOGLE_SEARCH_API = "https://www.googleapis.com/customsearch/v1"
MAX_QUERY_LENGTH = 160
MAX_RESULTS = 5


@aera.on_message(filters.command("google"))
async def google_search(_, message: Message):
    query = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not query:
        return await message.reply_text("Usage: /google search query")
    if len(query) > MAX_QUERY_LENGTH:
        return await message.reply_text(
            f"Search query must be {MAX_QUERY_LENGTH} characters or fewer."
        )
    if not GOOGLE_API_KEY or not GOOGLE_CSE_ID:
        return await message.reply_text(
            "Google search is not configured. Set GOOGLE_API_KEY and GOOGLE_CSE_ID in the private environment."
        )

    status = await message.reply_text("Searching Google…")
    params = {
        "key": GOOGLE_API_KEY,
        "cx": GOOGLE_CSE_ID,
        "q": query,
        "num": MAX_RESULTS,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=4.0)) as client:
            response = await client.get(GOOGLE_SEARCH_API, params=params)
            response.raise_for_status()
            payload = response.json()
        items = payload.get("items", []) if isinstance(payload, dict) else []
        lines = [f"<b>Google results for:</b> {html.escape(query)}"]
        for item in items[:MAX_RESULTS]:
            title = html.escape(str(item.get("title", "Untitled"))[:180])
            snippet = html.escape(str(item.get("snippet", ""))[:350])
            link = str(item.get("link", ""))
            parsed = urlparse(link)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                continue
            safe_link = html.escape(link, quote=True)
            lines.append(f'• <a href="{safe_link}">{title}</a>\n{snippet}')
        if len(lines) == 1:
            return await status.edit_text("No Google results found for that query.")
        await status.edit_text(
            "\n\n".join(lines),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except (httpx.HTTPError, ValueError, TypeError):
        await status.edit_text("Google search is temporarily unavailable. Check the API key, search-engine ID, quota, and network.")


__all__ = ["google_search"]
