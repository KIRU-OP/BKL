"""Optional OMDb, Alpha Vantage, and AlphaCoders integrations."""
import math
import random

import httpx
from pyrogram import filters

from aera import aera, LOGGER
from config import OMDB_API_KEY, ALPHAVANTAGE_API_KEY, WALLPAPER_API_KEY

TIMEOUT = httpx.Timeout(20.0, connect=8.0)


@aera.on_message(filters.command("imdb"))
async def imdb_search(_, message):
    if not OMDB_API_KEY:
        return await message.reply_text(
            "IMDb search is not configured. Set OMDB_API_KEY in your private .env file."
        )
    query = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not query:
        return await message.reply_text("Usage: /imdb movie or series name")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                "https://www.omdbapi.com/",
                params={"apikey": OMDB_API_KEY, "t": query, "plot": "short"},
            )
            response.raise_for_status()
            data = response.json()
        if data.get("Response") != "True":
            return await message.reply_text(data.get("Error", "No title found."))
        imdb_id = data.get("imdbID", "")
        text = (
            f"{data.get('Title', query)} ({data.get('Year', 'N/A')})\n"
            f"Type: {data.get('Type', 'N/A')} | Rated: {data.get('Rated', 'N/A')}\n"
            f"Genre: {data.get('Genre', 'N/A')}\n"
            f"Runtime: {data.get('Runtime', 'N/A')}\n"
            f"Director: {data.get('Director', 'N/A')}\n"
            f"Actors: {data.get('Actors', 'N/A')}\n"
            f"IMDb rating: {data.get('imdbRating', 'N/A')}\n\n"
            f"{data.get('Plot', 'No plot available.')}\n"
            f"https://www.imdb.com/title/{imdb_id}/"
        )
        poster = data.get("Poster")
        if poster and poster != "N/A":
            await message.reply_photo(poster, caption=text[:1024])
        else:
            await message.reply_text(text[:4000], disable_web_page_preview=True)
    except Exception:
        LOGGER.exception("OMDb request failed")
        await message.reply_text(
            "IMDb provider request failed. Check the API key and try again."
        )


@aera.on_message(filters.command("cash"))
async def currency_convert(_, message):
    if not ALPHAVANTAGE_API_KEY:
        return await message.reply_text(
            "Currency conversion is not configured. Set ALPHAVANTAGE_API_KEY in your private .env file."
        )
    parts = message.text.split()
    if len(parts) != 4:
        return await message.reply_text(
            "Usage: /cash amount FROM TO\nExample: /cash 100 USD INR"
        )
    try:
        amount = float(parts[1])
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError
    except ValueError:
        return await message.reply_text("Enter a valid positive amount.")
    source, target = parts[2].upper(), parts[3].upper()
    if not source.isalpha() or not target.isalpha() or len(source) != 3 or len(target) != 3:
        return await message.reply_text(
            "Use three-letter currency codes, e.g. USD and INR."
        )
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                "https://www.alphavantage.co/query",
                params={
                    "function": "CURRENCY_EXCHANGE_RATE",
                    "from_currency": source,
                    "to_currency": target,
                    "apikey": ALPHAVANTAGE_API_KEY,
                },
            )
            response.raise_for_status()
            data = response.json()
        rate = float(data["Realtime Currency Exchange Rate"]["5. Exchange Rate"])
        await message.reply_text(
            f"{amount:g} {source} = {amount * rate:.5f} {target}\nRate: {rate:.6f}"
        )
    except Exception:
        LOGGER.exception("Currency conversion failed")
        await message.reply_text(
            "Currency provider did not return a rate. Check the API key or try later."
        )


@aera.on_message(filters.command("wall"))
async def wallpaper_search(_, message):
    if not WALLPAPER_API_KEY:
        return await message.reply_text(
            "Wallpaper search is not configured. Set WALLPAPER_API_KEY in your private .env file."
        )
    query = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not query:
        return await message.reply_text("Usage: /wall wallpaper topic")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.get(
                "https://wall.alphacoders.com/api2.0/get.php",
                params={
                    "auth": WALLPAPER_API_KEY,
                    "method": "search",
                    "term": query,
                },
            )
            response.raise_for_status()
            data = response.json()
        wallpapers = data.get("wallpapers") or []
        if not data.get("success") or not wallpapers:
            return await message.reply_text("No wallpapers found for that search.")
        item = random.choice(wallpapers)
        image_url = (item.get("url_image") or "").replace("\\", "")
        if not image_url.startswith("https://"):
            return await message.reply_text(
                "The wallpaper provider returned an invalid image URL."
            )
        await message.reply_photo(image_url, caption=query[:1024])
    except Exception:
        LOGGER.exception("Wallpaper provider request failed")
        await message.reply_text(
            "Wallpaper provider request failed. Check the API key and try again."
        )


__all__ = ["imdb_search", "currency_convert", "wallpaper_search"]
