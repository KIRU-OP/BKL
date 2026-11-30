"""Central command disabling for group members.

Admins can disable ordinary bot commands for non-admin members. Admins retain
access so a misconfiguration cannot lock the group moderators out.
"""
import re

from pyrogram import StopPropagation, filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera
from aera.database.aera import group_settings


COMMAND_RE = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@[A-Za-z0-9_]{5,})?(?:\s|$)")


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


async def _admin_or_unverified(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        # Do not suppress a command when the sender's admin status is unknown.
        return True


def _command_name(message: Message):
    content = message.text or message.caption or ""
    match = COMMAND_RE.match(content)
    return match.group(1).lower() if match else None


@aera.on_message(filters.command("disable") & filters.group)
async def disable_command(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can disable commands.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /disable command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name without spaces.")
    await group_settings.update_one(
        {"_id": message.chat.id},
        {"$addToSet": {"disabled_commands": name}},
        upsert=True,
    )
    await message.reply_text(f"/{name} disabled for non-admin members.")


@aera.on_message(filters.command("enable") & filters.group)
async def enable_command(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can enable commands.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /enable command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name without spaces.")
    result = await group_settings.update_one(
        {"_id": message.chat.id},
        {"$pull": {"disabled_commands": name}},
    )
    await message.reply_text(f"/{name} enabled for group members.")


@aera.on_message(filters.command("disabled") & filters.group)
async def list_disabled_commands(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can view disabled commands.")
    doc = await group_settings.find_one({"_id": message.chat.id}) or {}
    names = sorted(set(doc.get("disabled_commands", [])))
    await message.reply_text(
        "Disabled commands:\n" + ("\n".join(f"• /{name}" for name in names) if names else "None")
    )


@aera.on_message(filters.group & filters.incoming & ~filters.service, group=-2)
async def enforce_disabled_commands(_, message: Message):
    user = message.from_user
    if not user or user.is_bot:
        return
    name = _command_name(message)
    if not name or await _admin_or_unverified(message.chat.id, user.id):
        return
    doc = await group_settings.find_one(
        {"_id": message.chat.id}, {"disabled_commands": 1}
    ) or {}
    if name in doc.get("disabled_commands", []):
        raise StopPropagation


__all__ = [
    "disable_command", "enable_command", "list_disabled_commands",
    "enforce_disabled_commands",
]
