"""Anime and airing information adapted from GojoRobot using AniList GraphQL.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""
import html

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message


from aera import aera


ANILIST_API = "https://graphql.anilist.co"
ANIME_QUERY = """
query ($search: String) {
  Media (type: ANIME, search: $search) {
    id
    title { romaji english native }
    episodes
    format
    status
    averageScore
    genres
    siteUrl
    nextAiringEpisode { episode timeUntilAiring }
  }
}
"""


async def _lookup_anime(name: str):
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        response = await client.post(
            ANILIST_API,
            json={"query": ANIME_QUERY, "variables": {"search": name}},
        )
        response.raise_for_status()
        payload = response.json()
    if payload.get("errors"):
        return None
    return payload.get("data", {}).get("Media")


@aera.on_message(filters.command("anime"))
async def anime_lookup(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /anime <anime name>")
    name = message.text.split(None, 1)[1].strip()
    if not name or len(name) > 100:
        return await message.reply_text("Please provide an anime name under 100 characters.")

    status = await message.reply_text("Searching AniList…")
    try:
        media = await _lookup_anime(name)
        if not media:
            return await status.edit_text("Anime not found. Try another title.")

        title = media.get("title") or {}
        display_title = title.get("english") or title.get("romaji") or name
        native = title.get("native")
        genres = ", ".join(media.get("genres") or []) or "N/A"
        score = media.get("averageScore")
        lines = [
            f"<b>{html.escape(display_title)}</b>",
            f"Format: {html.escape(str(media.get('format') or 'N/A'))}",
            f"Status: {html.escape(str(media.get('status') or 'N/A'))}",
            f"Episodes: {html.escape(str(media.get('episodes') or 'N/A'))}",
            f"Score: {html.escape(str(score if score is not None else 'N/A'))}/100",
            f"Genres: {html.escape(genres)}",
        ]
        if native:
            lines.insert(1, f"Native title: {html.escape(native)}")
        airing = media.get("nextAiringEpisode")
        if airing:
            seconds = int(airing.get("timeUntilAiring") or 0)
            hours, remainder = divmod(max(seconds, 0), 3600)
            days, hours = divmod(hours, 24)
            countdown = f"{days}d {hours}h {remainder // 60}m"
            lines.append(
                f"Next episode: {html.escape(str(airing.get('episode')))} "
                f"(in {countdown})"
            )
        url = media.get("siteUrl")
        if url:
            lines.append(f'<a href="{html.escape(url, quote=True)}">More information on AniList</a>')
        await status.edit_text("\n".join(lines), parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
        await status.edit_text(f"AniList lookup failed: {html.escape(str(exc)[:220])}")


@aera.on_message(filters.command("airing"))
async def anime_airing(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /airing <anime name>")
    name = message.text.split(None, 1)[1].strip()
    if not name or len(name) > 100:
        return await message.reply_text("Please provide an anime name under 100 characters.")

    status = await message.reply_text("Checking the next episode…")
    try:
        media = await _lookup_anime(name)
        if not media:
            return await status.edit_text("Anime not found. Try another title.")
        title = media.get("title") or {}
        display_title = title.get("english") or title.get("romaji") or name
        airing = media.get("nextAiringEpisode")
        if not airing:
            return await status.edit_text(
                f"<b>{html.escape(display_title)}</b>\nNo upcoming episode is listed on AniList.",
                parse_mode=ParseMode.HTML,
            )
        seconds = max(int(airing.get("timeUntilAiring") or 0), 0)
        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes = seconds // 60
        await status.edit_text(
            f"<b>{html.escape(display_title)}</b>\n"
            f"Next episode: <b>{html.escape(str(airing.get('episode')))}</b>\n"
            f"Airing in: {days}d {hours}h {minutes}m",
            parse_mode=ParseMode.HTML,
        )
    except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
        await status.edit_text(f"AniList lookup failed: {html.escape(str(exc)[:220])}")


__all__ = ["anime_lookup", "anime_airing"]
