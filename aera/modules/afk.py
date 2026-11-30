"""AFK status and mention notifications, ported for Aera's Pyrogram/Motor stack."""

from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera
from aera.database.aera import afk as afk_store
MAX_REASON_LENGTH = 180


async def _set_afk(user_id: int, reason: str) -> None:
    await afk_store.update_one(
        {"_id": user_id},
        {"$set": {"reason": reason, "since": datetime.now(timezone.utc)}},
        upsert=True,
    )


async def _clear_afk(user_id: int):
    return await afk_store.find_one_and_delete({"_id": user_id})


async def _get_afk(user_id: int):
    return await afk_store.find_one({"_id": user_id})


def _format_duration(since) -> str:
    if not isinstance(since, datetime):
        return "an unknown time"
    if since.tzinfo is None:
        since = since.replace(tzinfo=timezone.utc)
    seconds = max(0, int((datetime.now(timezone.utc) - since).total_seconds()))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if not parts or seconds:
        parts.append(f"{seconds}s")
    return " ".join(parts[:3])


@aera.on_message(filters.command("afk"))
async def set_afk(_, message: Message):
    if not message.from_user:
        return
    reason = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    reason = reason[:MAX_REASON_LENGTH]
    await _set_afk(message.from_user.id, reason)
    suffix = f"\nReason: {reason}" if reason else ""
    await message.reply_text(f"{message.from_user.first_name} is now AFK.{suffix}", parse_mode=ParseMode.DISABLED)


@aera.on_message(filters.command("back"))
async def back_from_afk(_, message: Message):
    if not message.from_user:
        return
    previous = await _clear_afk(message.from_user.id)
    if previous:
        await message.reply_text(f"Welcome back, {message.from_user.first_name}! You were AFK for {_format_duration(previous.get('since'))}.", parse_mode=ParseMode.DISABLED)
    else:
        await message.reply_text("You are not marked as AFK.")


@aera.on_message(filters.incoming & ~filters.service, group=2)
async def afk_activity(_, message: Message):
    if not message.from_user or message.from_user.is_bot:
        return
    content = message.text or message.caption or ""
    command = content.split(None, 1)[0].split("@", 1)[0].lower() if content.startswith("/") else ""
    if command in ("/afk", "/back"):
        return

    # Any normal incoming message clears their AFK status in private or group chats.
    previous = await _clear_afk(message.from_user.id)
    if previous:
        await message.reply_text(f"Welcome back, {message.from_user.first_name}! You were AFK for {_format_duration(previous.get('since'))}.", parse_mode=ParseMode.DISABLED)

    # Notify when a message replies to an AFK user or mentions them.
    targets = set()
    if message.reply_to_message and message.reply_to_message.from_user:
        targets.add(message.reply_to_message.from_user.id)
    entities = message.entities or message.caption_entities or []
    for entity in entities:
        if entity.user:
            targets.add(entity.user.id)

    for user_id in targets:
        if user_id == message.from_user.id:
            continue
        status = await _get_afk(user_id)
        if not status:
            continue
        reason = status.get("reason") or "No reason given"
        await message.reply_text(f"That user is currently AFK for {_format_duration(status.get('since'))}.\nReason: {reason}", parse_mode=ParseMode.DISABLED)


__all__ = ["set_afk", "afk_activity"]
