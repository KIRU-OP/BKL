"""Owner-managed global ignored-user list for Aera.

Inspired by GojoRobot's blacklistusers feature; adapted to Pyrogram 2.x
and MongoDB. Ignored users' messages are stopped before Aera handlers run.
"""
from datetime import datetime, timezone
from html import escape

from pyrogram import StopPropagation, filters
from pyrogram.errors import RPCError
from pyrogram.types import Message

from config import OWNER_ID
from aera import aera
from aera.database.aera import ignored_users


async def _is_owner(message: Message) -> bool:
    if message.from_user and OWNER_ID and message.from_user.id == OWNER_ID:
        return True
    await message.reply_text("Only the configured bot owner can manage ignored users.")
    return False


async def _resolve_target(message: Message):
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


@aera.on_message(filters.command("ignore"))
async def ignore_user(_, message: Message):
    if not await _is_owner(message):
        return
    target = await _resolve_target(message)
    if not target:
        return await message.reply_text("Reply to a user or use /ignore <user_id> [reason].")
    if target.id in (OWNER_ID, aera.me.id) or target.is_bot:
        return await message.reply_text("The bot owner and bot accounts cannot be ignored.")

    reason_parts = message.command[1:] if message.reply_to_message else message.command[2:]
    reason = " ".join(reason_parts).strip() or "No reason provided"
    await ignored_users.update_one(
        {"_id": target.id},
        {"$set": {
            "user_id": target.id,
            "first_name": target.first_name or "",
            "username": target.username,
            "reason": reason[:300],
            "ignored_by": message.from_user.id,
            "created_at": datetime.now(timezone.utc),
        }},
        upsert=True,
    )
    await message.reply_text(
        f"{target.mention} has been added to Aera's ignored-user list. "
        "Their messages will no longer trigger Aera handlers."
    )


@aera.on_message(filters.command("notice"))
async def notice_user(_, message: Message):
    if not await _is_owner(message):
        return
    target = await _resolve_target(message)
    if not target:
        return await message.reply_text("Reply to a user or use /notice <user_id>.")
    if target.id in (OWNER_ID, aera.me.id):
        return await message.reply_text("That account is not in the ignored-user list.")
    result = await ignored_users.delete_one({"_id": target.id})
    await message.reply_text(
        f"{target.mention} can use Aera again."
        if result.deleted_count else "That user is not in the ignored-user list."
    )


@aera.on_message(filters.command("ignoredlist"))
async def ignored_list(_, message: Message):
    if not await _is_owner(message):
        return
    entries = []
    async for item in ignored_users.find({}).sort("created_at", -1).limit(15):
        user_id = int(item.get("user_id", item.get("_id")))
        name = escape(str(item.get("first_name") or "Unknown")[:80])
        username = f" (@{escape(str(item['username']))})" if item.get("username") else ""
        reason = escape(str(item.get("reason") or "No reason provided")[:100])
        entries.append(f"• <code>{user_id}</code> — {name}{username}\n  {reason}")
    await message.reply_text(
        "<b>Ignored users (latest 15)</b>\n" + ("\n".join(entries) if entries else "No ignored users."),
        parse_mode="html",
        disable_web_page_preview=True,
    )


@aera.on_message(filters.incoming & ~filters.service, group=-1)
async def stop_ignored_users(_, message: Message):
    user = message.from_user
    if not user or user.is_bot or user.id == OWNER_ID:
        return
    if await ignored_users.find_one({"_id": user.id}, {"_id": 1}):
        raise StopPropagation


@aera.on_callback_query(group=-1)
async def stop_ignored_callbacks(_, query):
    user = query.from_user
    if not user or user.is_bot or user.id == OWNER_ID:
        return
    if await ignored_users.find_one({"_id": user.id}, {"_id": 1}):
        await query.answer("You cannot use Aera controls.", show_alert=True)
        raise StopPropagation


__all__ = [
    "ignore_user", "notice_user", "ignored_list",
    "stop_ignored_users", "stop_ignored_callbacks",
]
