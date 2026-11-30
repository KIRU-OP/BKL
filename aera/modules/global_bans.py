"""Owner-managed global bans, adapted for Aera's Pyrogram + MongoDB runtime.

Inspired by GojoRobot's global moderation concepts; implementation is native
to Aera. Only the configured bot owner can add or remove global-ban records.
"""
from datetime import datetime, timezone
from html import escape

from pyrogram import StopPropagation, filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError

from config import OWNER_ID
from aera import aera
from aera.database.aera import global_bans


async def _is_owner(message):
    if message.from_user and OWNER_ID and message.from_user.id == OWNER_ID:
        return True
    await message.reply_text("Only the configured bot owner can manage global bans.")
    return False


async def _resolve_target(message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if len(message.command) < 2:
        return None
    raw = message.command[1].strip()
    try:
        return await aera.get_users(int(raw))
    except (ValueError, RPCError):
        try:
            return await aera.get_users(raw)
        except RPCError:
            return None


@aera.on_message(filters.command("gban"))
async def add_global_ban(_, message):
    if not await _is_owner(message):
        return
    target = await _resolve_target(message)
    if not target:
        return await message.reply_text("Reply to a user or use /gban <user_id> [reason].")
    if target.id in (OWNER_ID, aera.me.id) or target.is_bot:
        return await message.reply_text("This account cannot be globally banned.")
    reason_parts = message.command[1:] if message.reply_to_message else message.command[2:]
    reason = " ".join(reason_parts).strip() or "No reason provided"
    now = datetime.now(timezone.utc)
    await global_bans.update_one(
        {"_id": target.id},
        {"$set": {
            "user_id": target.id,
            "username": target.username,
            "first_name": target.first_name or "",
            "reason": reason[:500],
            "banned_by": message.from_user.id,
            "created_at": now,
        }},
        upsert=True,
    )
    await message.reply_text(
        f"Global ban saved for {target.mention}. They will be removed from groups "
        "where Aera has the required administrator permission."
    )


@aera.on_message(filters.command("ungban"))
async def remove_global_ban(_, message):
    if not await _is_owner(message):
        return
    target = await _resolve_target(message)
    if not target:
        return await message.reply_text("Reply to a user or use /ungban <user_id>.")
    result = await global_bans.delete_one({"_id": target.id})
    await message.reply_text(
        f"Global ban removed for {target.mention}."
        if result.deleted_count else "That user is not in the global-ban list."
    )


@aera.on_message(filters.command("gbanlist"))
async def list_global_bans(_, message):
    if not await _is_owner(message):
        return
    entries = []
    async for item in global_bans.find({}).sort("created_at", -1).limit(20):
        user_id = int(item.get("user_id", item.get("_id")))
        username = f" (@{escape(item['username'])})" if item.get("username") else ""
        reason = escape(str(item.get("reason", "No reason provided"))[:120])
        entries.append(f"• <code>{user_id}</code>{username} — {reason}")
    await message.reply_text(
        "<b>Global bans (latest 20)</b>\n" + ("\n".join(entries) if entries else "No global bans."),
        parse_mode="html",
        disable_web_page_preview=True,
    )


@aera.on_message(filters.group & ~filters.service, group=-4)
async def enforce_global_bans(_, message):
    user = message.from_user
    if not user or user.is_bot or user.id == OWNER_ID:
        return
    record = await global_bans.find_one({"_id": user.id})
    if not record:
        return
    try:
        member = await aera.get_chat_member(message.chat.id, user.id)
        if member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
            return
        bot_member = await aera.get_chat_member(message.chat.id, aera.me.id)
        if (
            bot_member.status == ChatMemberStatus.OWNER
            or bool(getattr(getattr(bot_member, "privileges", None), "can_restrict_members", False))
        ):
            await aera.ban_chat_member(message.chat.id, user.id)
    except RPCError:
        # Missing permissions, inaccessible chats, or an already-banned member
        # must not crash update processing in other groups.
        pass
    raise StopPropagation


__all__ = ["add_global_ban", "remove_global_ban", "list_global_bans", "enforce_global_bans"]
