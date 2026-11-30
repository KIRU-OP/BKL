"""Command-message cleanup settings for groups (GojoRobot-inspired).

When enabled, Aera removes command messages after their handlers have had a
chance to run. Admins can exempt selected commands from cleanup.
"""
import re

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from pyrogram.types import Message
from datetime import datetime, timezone

from config import OWNER_ID

from aera import aera
from aera.database.aera import global_cleaner, group_settings


COMMAND_RE = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@[A-Za-z0-9_]{5,})?(?:\s|$)")
PROTECTED_COMMANDS = {
    "cleanblue", "ignoreblue", "unignoreblue", "listblue",
    "help", "start", "disable", "enable", "disabled",
}


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


async def _bot_can_delete(chat_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(privileges and privileges.can_delete_messages)
    except RPCError:
        return False


@aera.on_message(filters.command("cleanblue") & filters.group)
async def cleanblue_settings(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can change command cleanup.")
    if len(message.command) < 2:
        doc = await group_settings.find_one({"_id": message.chat.id}) or {}
        enabled = bool(doc.get("clean_blue_enabled", False))
        return await message.reply_text(
            f"Command cleanup is {'ON' if enabled else 'OFF'}. Use /cleanblue on or /cleanblue off."
        )
    value = message.command[1].lower()
    if value not in ("on", "off", "yes", "no"):
        return await message.reply_text("Usage: /cleanblue on|off")
    enabled = value in ("on", "yes")
    await group_settings.update_one(
        {"_id": message.chat.id}, {"$set": {"clean_blue_enabled": enabled}}, upsert=True
    )
    await message.reply_text("Command cleanup enabled." if enabled else "Command cleanup disabled.")


@aera.on_message(filters.command("ignoreblue") & filters.group)
async def ignore_clean_command(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can edit the cleanup ignore list.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /ignoreblue command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name.")
    await group_settings.update_one(
        {"_id": message.chat.id}, {"$addToSet": {"clean_blue_ignored": name}}, upsert=True
    )
    await message.reply_text(f"/{name} will be kept in the chat.")


@aera.on_message(filters.command("unignoreblue") & filters.group)
async def unignore_clean_command(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can edit the cleanup ignore list.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /unignoreblue command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name.")
    await group_settings.update_one(
        {"_id": message.chat.id}, {"$pull": {"clean_blue_ignored": name}}
    )
    await message.reply_text(f"/{name} can be cleaned again.")


@aera.on_message(filters.command("listblue") & filters.group)
async def list_clean_ignored(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can view the cleanup ignore list.")
    doc = await group_settings.find_one({"_id": message.chat.id}) or {}
    names = sorted(set(doc.get("clean_blue_ignored", [])))
    await message.reply_text(
        "Commands kept in chat:\n" + ("\n".join(f"• /{name}" for name in names) if names else "None")
    )


async def _is_owner(message: Message) -> bool:
    return bool(OWNER_ID and message.from_user and message.from_user.id == OWNER_ID)


@aera.on_message(filters.command("globalignoreblue") & filters.private)
async def global_ignore_clean_command(_, message: Message):
    if not await _is_owner(message):
        return await message.reply_text("Only the configured bot owner can change global cleaner exemptions.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /globalignoreblue command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name.")
    await global_cleaner.update_one(
        {"_id": "settings"},
        {"$addToSet": {"ignored_commands": name}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    await message.reply_text(f"/{name} will never be removed by command cleanup.")


@aera.on_message(filters.command("globalunignoreblue") & filters.private)
async def global_unignore_clean_command(_, message: Message):
    if not await _is_owner(message):
        return await message.reply_text("Only the configured bot owner can change global cleaner exemptions.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /globalunignoreblue command_name")
    name = message.command[1].lstrip("/").split("@", 1)[0].lower()
    if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
        return await message.reply_text("Use a valid command name.")
    await global_cleaner.update_one(
        {"_id": "settings"},
        {"$pull": {"ignored_commands": name}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    await message.reply_text(f"/{name} can be removed by command cleanup again.")


@aera.on_message(filters.command("globalblue") & filters.private)
async def list_global_clean_ignored(_, message: Message):
    if not await _is_owner(message):
        return await message.reply_text("Only the configured bot owner can view global cleaner exemptions.")
    doc = await global_cleaner.find_one({"_id": "settings"}) or {}
    names = sorted(set(doc.get("ignored_commands", [])))
    await message.reply_text(
        "Globally exempt commands:\n" + ("\n".join(f"• /{name}" for name in names) if names else "None")
    )


@aera.on_message(filters.group & filters.incoming & ~filters.service, group=10)
async def clean_command_message(_, message: Message):
    content = message.text or message.caption or ""
    match = COMMAND_RE.match(content)
    if not match:
        return
    name = match.group(1).lower()
    if name in PROTECTED_COMMANDS:
        return
    global_config = await global_cleaner.find_one({"_id": "settings"}) or {}
    if name in global_config.get("ignored_commands", []):
        return
    config = await group_settings.find_one(
        {"_id": message.chat.id},
        {"clean_blue_enabled": 1, "clean_blue_ignored": 1},
    ) or {}
    if not config.get("clean_blue_enabled", False):
        return
    if name in config.get("clean_blue_ignored", []):
        return
    if not await _bot_can_delete(message.chat.id):
        return
    try:
        await message.delete()
    except RPCError:
        pass


__all__ = [
    "cleanblue_settings", "ignore_clean_command", "unignore_clean_command",
    "list_clean_ignored", "global_ignore_clean_command",
    "global_unignore_clean_command", "list_global_clean_ignored", "clean_command_message",
]
