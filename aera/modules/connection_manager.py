"""User-to-group connection manager (MongoDB, Pyrogram 2.x).

This module manages a user's verified connection to one group. It deliberately
does not proxy arbitrary admin commands; remote command execution needs a
separate per-command authorization audit.
"""
from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import RPCError

from aera import aera
from aera.database.aera import connections, group_settings


def _now():
    return datetime.now(timezone.utc)


async def _member(chat_id, user_id):
    try:
        return await aera.get_chat_member(chat_id, user_id)
    except RPCError:
        return None


async def _is_admin(chat_id, user_id):
    member = await _member(chat_id, user_id)
    return bool(member and member.status in (
        ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR
    ))


async def _can_connect(chat_id, user_id):
    member = await _member(chat_id, user_id)
    if not member or member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED):
        return False
    if member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
        return True
    settings = await group_settings.find_one({"_id": chat_id}) or {}
    return bool(settings.get("allow_connections", False))


async def _set_connection(user_id, chat):
    await connections.update_one(
        {"user_id": user_id},
        {"$set": {
            "chat_id": chat.id,
            "chat_title": chat.title or str(chat.id),
            "connected_at": _now(),
        }},
        upsert=True,
    )


@aera.on_message(filters.command("allowconnect") & filters.group)
async def allow_connect(_, message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can change connection settings.")
    if len(message.command) < 2:
        enabled = bool((await group_settings.find_one({"_id": message.chat.id}) or {}).get("allow_connections"))
        return await message.reply_text(f"Connections are currently {'enabled' if enabled else 'disabled'}.")
    value = message.command[1].lower()
    if value not in ("yes", "no", "on", "off"):
        return await message.reply_text("Usage: /allowconnect yes|no")
    enabled = value in ("yes", "on")
    await group_settings.update_one(
        {"_id": message.chat.id},
        {"$set": {"allow_connections": enabled}},
        upsert=True,
    )
    await message.reply_text("Member connections enabled." if enabled else "Member connections disabled.")


@aera.on_message(filters.command("connect"))
async def connect(_, message):
    if not message.from_user:
        return
    if message.chat.type != ChatType.PRIVATE:
        if not await _can_connect(message.chat.id, message.from_user.id):
            return await message.reply_text("You must be a group admin, or member connections must be enabled.")
        try:
            await aera.get_chat_member(message.chat.id, aera.me.id)
        except RPCError:
            return await message.reply_text("Aera must be a member of this group to connect.")
        await _set_connection(message.from_user.id, message.chat)
        return await message.reply_text(f"Connected to <b>{message.chat.title}</b>.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /connect <group_id_or_username>")
    try:
        chat = await aera.get_chat(message.command[1])
    except RPCError:
        return await message.reply_text("I couldn't access that group. Check its ID/username and make sure Aera is a member.")
    if chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return await message.reply_text("Please provide a group or supergroup.")
    if not await _can_connect(chat.id, message.from_user.id):
        return await message.reply_text("You are not authorized to connect to that group.")
    bot_member = await _member(chat.id, aera.me.id)
    if not bot_member:
        return await message.reply_text("Aera must be a member of that group.")
    await _set_connection(message.from_user.id, chat)
    await message.reply_text(f"Connected to <b>{chat.title}</b>.")


@aera.on_message(filters.command("connection"))
async def connection_status(_, message):
    if not message.from_user:
        return
    item = await connections.find_one({"user_id": message.from_user.id})
    if not item:
        return await message.reply_text("You are not connected to any group. Use /connect in a group or /connect <group_id> in private chat.")
    # Revalidate membership/permission on every status check.
    if not await _can_connect(item["chat_id"], message.from_user.id):
        await connections.delete_one({"user_id": message.from_user.id})
        return await message.reply_text("Your group access is no longer valid. The connection was removed.")
    try:
        chat = await aera.get_chat(item["chat_id"])
    except RPCError:
        await connections.delete_one({"user_id": message.from_user.id})
        return await message.reply_text("The connected group is no longer accessible. The connection was removed.")
    await message.reply_text(f"Connected group: <b>{chat.title}</b>\nID: <code>{chat.id}</code>")


@aera.on_message(filters.command("disconnect"))
async def disconnect(_, message):
    if not message.from_user:
        return
    result = await connections.delete_one({"user_id": message.from_user.id})
    await message.reply_text("Disconnected from your group." if result.deleted_count else "You are not connected.")


__all__ = ["allow_connect", "connect", "connection_status", "disconnect"]
