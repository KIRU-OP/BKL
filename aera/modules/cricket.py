"""Live cricket score feed adapted from GojoRobot for Aera.

Uses the public ESPNcricinfo RSS endpoint; availability depends on the provider.
"""
import html
import xml.etree.ElementTree as ET

import httpx
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError

from aera import aera, LOGGER

SCORE_URL = "https://static.cricinfo.com/rss/livescores.xml"
TIMEOUT = httpx.Timeout(12.0, connect=5.0)


async def _is_group_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


@aera.on_message(filters.command(["cs", "cricketscore"]))
async def cricket_scores(_, message):
    if message.chat.type in ("group", "supergroup"):
        if not message.from_user or not await _is_group_admin(message.chat.id, message.from_user.id):
            return await message.reply_text("Group admins can use this command. You can also check scores in my private chat.")
    status = await message.reply_text("Fetching the latest cricket scores…")
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True) as client:
            response = await client.get(SCORE_URL, headers={"User-Agent": "AeraBot/1.0"})
            response.raise_for_status()
        root = ET.fromstring(response.content)
        descriptions = [
            (node.text or "").strip()
            for node in root.findall(".//item/description")
            if (node.text or "").strip()
        ]
        if not descriptions:
            await status.edit_text("The cricket score feed has no live match updates right now.")
            return
        lines = ["🏏 **Latest cricket scores**", ""]
        for entry in descriptions[:15]:
            lines.append("• " + html.unescape(entry))
        output = "\n".join(lines)
        await status.edit_text(output[:4000], disable_web_page_preview=True)
    except (httpx.HTTPError, ET.ParseError, ValueError):
        LOGGER.exception("Cricket score feed request failed")
        await status.edit_text("Could not fetch cricket scores right now. Please try again later.")
