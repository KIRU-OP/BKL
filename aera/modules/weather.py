"""Weather lookup adapted from GojoRobot for BKL's async Pyrogram runtime.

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


@aera.on_message(filters.command(["weather", "wttr"]))
async def weather_lookup(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /weather <city or location>")

    location = message.text.split(None, 1)[1].strip()
    if not location or len(location) > 100:
        return await message.reply_text("Please provide a location under 100 characters.")

    status = await message.reply_text("Checking the weather…")
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            response = await client.get(
                "https://wttr.in/" + quote(location, safe=""),
                params={"format": "j1"},
                headers={"User-Agent": "AeraTelegramBot/1.0"},
            )
            response.raise_for_status()
            data = response.json()

        current = data["current_condition"][0]
        area = data.get("nearest_area", [{}])[0]
        area_name = area.get("areaName", [{}])[0].get("value", location)
        country = area.get("country", [{}])[0].get("value", "")
        description = current.get("weatherDesc", [{}])[0].get("value", "N/A")
        temp = current.get("temp_C", "N/A")
        feels = current.get("FeelsLikeC", "N/A")
        humidity = current.get("humidity", "N/A")
        wind = current.get("windspeedKmph", "N/A")
        result = (
            f"<b>Weather: {html.escape(area_name)}, {html.escape(country)}</b>\n"
            f"🌤 {html.escape(description)}\n"
            f"🌡 Temperature: <b>{html.escape(str(temp))}°C</b> "
            f"(feels like {html.escape(str(feels))}°C)\n"
            f"💧 Humidity: {html.escape(str(humidity))}%\n"
            f"💨 Wind: {html.escape(str(wind))} km/h\n\n"
            "<i>Source: wttr.in</i>"
        )
        await status.edit_text(result, parse_mode=ParseMode.HTML)
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
        await status.edit_text(f"Weather lookup failed: {html.escape(str(exc)[:220])}")


__all__ = ["weather_lookup"]
