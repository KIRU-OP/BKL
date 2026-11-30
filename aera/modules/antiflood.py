"""Configurable group anti-flood protection for Aera (Pyrogram 2.x + Motor)."""

from datetime import datetime, timedelta, timezone

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.types import ChatPermissions, Message

from aera import LOGGER, aera
from aera.database.aera import antiflood_settings as settings, antiflood_events as events, approvals as approval_store

DEFAULT_LIMIT = 6
WINDOW_SECONDS = 8
MUTE_SECONDS = 60


async def _admin_or_unverified(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        # Avoid muting a user when Telegram membership lookup is unavailable.
        return True


async def _bot_can_restrict(chat_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(
            member.status == ChatMemberStatus.ADMINISTRATOR
            and privileges
            and privileges.can_restrict_members
        )
    except Exception:
        return False


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except Exception:
        return False


@aera.on_message(filters.command("antiflood") & filters.group)
async def antiflood_command(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can change anti-flood settings.")

    args = message.command[1:]
    if not args:
        doc = await settings.find_one({"_id": message.chat.id}) or {}
        enabled = doc.get("enabled", False)
        limit = int(doc.get("limit", DEFAULT_LIMIT))
        return await message.reply_text(
            f"Anti-flood: {'ON' if enabled else 'OFF'}\nLimit: {limit} messages/{WINDOW_SECONDS}s\n"
            "Use /antiflood on, /antiflood off, or /antiflood limit 8"
        )

    action = args[0].lower()
    if action in ("on", "off"):
        await settings.update_one(
            {"_id": message.chat.id},
            {"$set": {"enabled": action == "on"}},
            upsert=True,
        )
        return await message.reply_text(f"Anti-flood turned {action.upper()}.")

    if action == "limit" and len(args) > 1 and args[1].isdigit():
        limit = int(args[1])
        if not 4 <= limit <= 20:
            return await message.reply_text("Limit must be between 4 and 20.")
        await settings.update_one(
            {"_id": message.chat.id},
            {"$set": {"limit": limit}},
            upsert=True,
        )
        return await message.reply_text(f"Anti-flood limit set to {limit} messages.")

    await message.reply_text("Usage: /antiflood on | off | limit 8")


@aera.on_message(filters.group & filters.text, group=5)
async def detect_flood(_, message: Message):
    # Commands should never count toward a user's flood-message threshold.
    if message.text and message.text.startswith("/"):
        return
    if not message.from_user or message.from_user.is_bot:
        return

    config = await settings.find_one({"_id": message.chat.id})
    if not config or not config.get("enabled", False):
        return
    if await _admin_or_unverified(message.chat.id, message.from_user.id):
        return
    if await approval_store.find_one(
        {"chat_id": message.chat.id, "user_id": message.from_user.id},
        {"_id": 1},
    ):
        return

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=WINDOW_SECONDS)
    key = {"chat_id": message.chat.id, "user_id": message.from_user.id}

    await events.update_one(
        key,
        {"$push": {"times": {"$each": [now], "$slice": -30}}},
        upsert=True,
    )
    record = await events.find_one(key, {"times": 1}) or {}
    recent = [stamp for stamp in record.get("times", []) if stamp >= cutoff]
    await events.update_one(key, {"$set": {"times": recent}})

    limit = int(config.get("limit", DEFAULT_LIMIT))
    if len(recent) < limit:
        return
    if not await _bot_can_restrict(message.chat.id):
        LOGGER.warning("Anti-flood is enabled in %s but the bot lacks restrict-members permission", message.chat.id)
        await events.delete_one(key)
        return

    try:
        await aera.restrict_chat_member(
            message.chat.id,
            message.from_user.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=now + timedelta(seconds=MUTE_SECONDS),
        )
        await events.delete_one(key)
        await message.reply_text(
            f"{message.from_user.mention} muted for {MUTE_SECONDS}s due to flooding."
        )
    except Exception as exc:
        LOGGER.warning("Anti-flood could not restrict user in %s: %s", message.chat.id, exc)
        await events.delete_one(key)


__all__ = ["antiflood_command", "detect_flood"]
