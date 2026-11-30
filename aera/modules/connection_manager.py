"""User-to-group connection manager (MongoDB, Pyrogram 2.x).

This module manages a user's verified connection to one group. It deliberately
does not proxy arbitrary admin commands; remote command execution needs a
separate per-command authorization audit.
"""
from datetime import datetime, timezone
from html import escape

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import RPCError

from aera import aera
from aera.database.aera import connection_history, connections, group_settings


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
    connected_at = _now()
    await connections.update_one(
        {"user_id": user_id},
        {"$set": {
            "chat_id": chat.id,
            "chat_title": chat.title or str(chat.id),
            "connected_at": connected_at,
        }},
        upsert=True,
    )
    await connection_history.insert_one({
        "user_id": user_id,
        "chat_id": chat.id,
        "chat_title": chat.title or str(chat.id),
        "action": "connect",
        "connected_at": connected_at,
    })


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


@aera.on_message(filters.command("connectionhistory"))
async def connection_history_list(_, message):
    if not message.from_user:
        return
    try:
        limit = max(1, min(int(message.command[1]), 20)) if len(message.command) > 1 else 10
    except ValueError:
        return await message.reply_text("Usage: /connectionhistory [1-20]")
    entries = await connection_history.find(
        {"user_id": message.from_user.id}
    ).sort("connected_at", -1).limit(limit).to_list(length=limit)
    if not entries:
        return await message.reply_text("No connection history found.")
    lines = []
    for item in entries:
        title = escape(str(item.get("chat_title") or item.get("chat_id")))
        action = escape(str(item.get("action", "connection")))
        stamp = item.get("connected_at")
        when = stamp.strftime("%Y-%m-%d %H:%M UTC") if stamp else "Unknown time"
        lines.append(f"• <b>{action.title()}</b> — {title} (<code>{item.get('chat_id')}</code>)\n  {when}")
    await message.reply_text(
        "<b>Your connection history</b>\n" + "\n".join(lines),
        parse_mode="html",
        disable_web_page_preview=True,
    )


@aera.on_message(filters.command("clearconnectionhistory"))
async def clear_connection_history(_, message):
    if not message.from_user:
        return
    await connection_history.delete_many({"user_id": message.from_user.id})
    await message.reply_text("Your connection history has been cleared.")


@aera.on_message(filters.command("disconnect"))
async def disconnect(_, message):
    if not message.from_user:
        return
    current = await connections.find_one({"user_id": message.from_user.id})
    result = await connections.delete_one({"user_id": message.from_user.id})
    if result.deleted_count and current:
        await connection_history.insert_one({
            "user_id": message.from_user.id,
            "chat_id": current["chat_id"],
            "chat_title": current.get("chat_title", str(current["chat_id"])),
            "action": "disconnect",
            "connected_at": _now(),
        })
    await message.reply_text("Disconnected from your group." if result.deleted_count else "You are not connected.")


__all__ = ["allow_connect", "connect", "connection_status", "disconnect", "connection_history_list", "clear_connection_history"]
