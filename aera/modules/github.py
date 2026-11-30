"""GitHub public profile lookup, adapted from GojoRobot for Aera."""
import html
import re
from urllib.parse import urlparse

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera


GITHUB_USER_API = "https://api.github.com/users/{}"
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
TIMEOUT = httpx.Timeout(12.0, connect=5.0)


@aera.on_message(filters.command("github"))
async def github_profile(_, message: Message):
    username = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not username:
        return await message.reply_text("Usage: /github username")
    if not USERNAME_RE.fullmatch(username):
        return await message.reply_text("Enter a valid GitHub username.")

    status = await message.reply_text("Fetching GitHub profile…")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
            response = await client.get(
                GITHUB_USER_API.format(username),
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": "AeraTelegramBot/1.0",
                },
            )
        if response.status_code == 404:
            return await status.edit_text("GitHub user not found.")
        if response.status_code == 403:
            return await status.edit_text("GitHub API rate limit reached. Try again later.")
        response.raise_for_status()
        data = response.json()

        login = html.escape(str(data.get("login") or username))
        name = html.escape(str(data.get("name") or "Not provided"))
        bio = html.escape(str(data.get("bio") or "Not provided")[:500])
        company = html.escape(str(data.get("company") or "Not provided"))
        location = html.escape(str(data.get("location") or "Not provided"))
        blog = str(data.get("blog") or "").strip()
        if blog and not blog.startswith(("https://", "http://")):
            blog = "https://" + blog
        blog_url = html.escape(blog, quote=True) if blog else ""
        profile_url = html.escape(str(data.get("html_url") or ""), quote=True)
        created = html.escape(str(data.get("created_at") or "Unknown")[:10])
        repos = int(data.get("public_repos") or 0)
        followers = int(data.get("followers") or 0)
        following = int(data.get("following") or 0)

        text = (
            f"<b>GitHub profile: {login}</b>\n"
            f"<b>Name:</b> {name}\n"
            f"<b>Bio:</b> {bio}\n"
            f"<b>Company:</b> {company}\n"
            f"<b>Location:</b> {location}\n"
            f"<b>Created:</b> {created}\n"
            f"<b>Public repositories:</b> {repos}\n"
            f"<b>Followers:</b> {followers}\n"
            f"<b>Following:</b> {following}\n"
            f'<a href="{profile_url}">Open GitHub profile</a>'
        )
        if blog_url:
            text += f'\n<a href="{blog_url}">Website</a>'

        avatar = str(data.get("avatar_url") or "")
        parsed = urlparse(avatar)
        if parsed.scheme == "https" and parsed.hostname == "avatars.githubusercontent.com":
            try:
                await aera.send_photo(
                    message.chat.id,
                    avatar,
                    caption=text[:1024],
                    parse_mode=ParseMode.HTML,
                    reply_to_message_id=message.id,
                )
            except RPCError:
                await status.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
            else:
                await status.delete()
        else:
            await status.edit_text(text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except (httpx.HTTPError, ValueError, TypeError) as exc:
        await status.edit_text("GitHub profile lookup failed. Try again later.")


__all__ = ["github_profile"]
