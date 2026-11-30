"""Place geocoding adapted from GojoRobot for Aera's async Pyrogram runtime.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
Uses OpenStreetMap Nominatim with a descriptive User-Agent and a one-request-per-second limit.
"""
import asyncio
import html
import time
from urllib.parse import quote

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_request_lock = asyncio.Lock()
_last_request = 0.0


async def _geocode(query: str):
    global _last_request
    async with _request_lock:
        wait = 1.0 - (time.monotonic() - _last_request)
        if wait > 0:
            await asyncio.sleep(wait)
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(
                NOMINATIM_URL,
                params={"q": query, "format": "jsonv2", "limit": 1},
                headers={"User-Agent": "AeraTelegramBot/1.0 (https://github.com/KIRU-OP/BKL)"},
            )
            _last_request = time.monotonic()
            response.raise_for_status()
            results = response.json()
    return results[0] if results else None


@aera.on_message(filters.command("gps"))
async def gps_lookup(_, message: Message):
    query = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not query:
        return await message.reply_text("Usage: /gps <place or address>")
    if len(query) > 150:
        return await message.reply_text("Please keep the place name under 150 characters.")

    status = await message.reply_text("Finding the location…")
    try:
        result = await _geocode(query)
        if not result:
            return await status.edit_text("I couldn't find that place. Try a more specific name.")

        latitude = float(result["lat"])
        longitude = float(result["lon"])
        address = html.escape(result.get("display_name", query))
        maps_url = f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}"
        await status.edit_text(
            f"<b>Location found</b>\n{address}\n"
            f"Latitude: <code>{latitude:.6f}</code>\n"
            f"Longitude: <code>{longitude:.6f}</code>\n"
            f'<a href="{maps_url}">Open in Google Maps</a>',
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
        await status.edit_text(f"Location lookup failed: {html.escape(str(exc)[:200])}")


__all__ = ["gps_lookup"]
