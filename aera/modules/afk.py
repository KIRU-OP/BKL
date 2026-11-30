"""AFK status and mention notifications, ported for Aera's Pyrogram/Motor stack."""

from datetime import datetime, timezone

from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.types import Message

from aera import aera, db

afk_store = db.gojo_afk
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


@aera.on_message(filters.command("afk") & filters.private | (filters.command("afk") & filters.group))
async def set_afk(_, message: Message):
    if not message.from_user:
        return
    reason = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    reason = reason[:MAX_REASON_LENGTH]
    await _set_afk(message.from_user.id, reason)
    suffix = f"\nReason: {reason}" if reason else ""
    await message.reply_text(f"{message.from_user.first_name} is now AFK.{suffix}")


@aera.on_message(filters.group & filters.text & ~filters.command, group=2)
async def afk_activity(_, message: Message):
    if not message.from_user:
        return

    # Any normal message from an AFK user clears their status.
    previous = await _clear_afk(message.from_user.id)
    if previous:
        await message.reply_text(f"Welcome back, {message.from_user.mention}! AFK status cleared.")

    # Notify when a message replies to an AFK user or mentions them.
    targets = set()
    if message.reply_to_message and message.reply_to_message.from_user:
        targets.add(message.reply_to_message.from_user.id)
    for entity in message.entities or []:
        if entity.user:
            targets.add(entity.user.id)

    for user_id in targets:
        if user_id == message.from_user.id:
            continue
        status = await _get_afk(user_id)
        if not status:
            continue
        reason = status.get("reason") or "No reason given"
        await message.reply_text(f"That user is currently AFK.\nReason: {reason}")


__all__ = ["set_afk", "afk_activity"]
