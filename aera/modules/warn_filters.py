"""MongoDB-backed warning filters adapted for Aera's Pyrogram runtime."""
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera
from aera.modules.moderation import _apply_warn_limit, _log_action
from aera.database.aera import (
    group_settings,
    approvals as approval_store,
    warn_filter_cooldowns,
    warn_filters,
    warnings,
)


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        # Fail closed: never treat an unverifiable sender as an administrator.
        return False


async def _admin_or_unverified(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        # Skip automatic warnings if Telegram cannot verify the user's status.
        return True


async def _bot_can_restrict(chat_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(privileges and privileges.can_restrict_members)
    except RPCError:
        return False


def _trigger(message: Message):
    raw = message.text or message.caption or ""
    if raw.startswith("/"):
        return None
    content = raw.casefold()
    return content if content else None


@aera.on_message(filters.command("warnfilter") & filters.group)
async def add_warn_filter(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can add warning filters.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /warnfilter keyword [reason]")
    trigger = message.command[1].strip().casefold()
    if not 2 <= len(trigger) <= 64:
        return await message.reply_text("Filter keyword must be 2–64 characters.")
    reason = " ".join(message.command[2:]).strip() or f"Matched warning filter: {trigger}"
    await warn_filters.update_one(
        {"chat_id": message.chat.id, "trigger": trigger},
        {"$set": {
            "reason": reason[:300],
            "created_by": message.from_user.id,
            "created_at": datetime.now(timezone.utc),
        }},
        upsert=True,
    )
    await message.reply_text(f"Warning filter added: {trigger}")


@aera.on_message(filters.command("warnstop") & filters.group)
async def remove_warn_filter(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can remove warning filters.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /warnstop keyword")
    trigger = message.command[1].strip().casefold()
    result = await warn_filters.delete_one({"chat_id": message.chat.id, "trigger": trigger})
    await message.reply_text(
        f"Warning filter removed: {trigger}"
        if result.deleted_count else "That warning filter was not found."
    )


@aera.on_message(filters.command("warnfilters") & filters.group)
async def list_warn_filters(_, message: Message):
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can view warning filters.")
    entries = []
    async for item in warn_filters.find({"chat_id": message.chat.id}).sort("trigger", 1).limit(30):
        entries.append(f"• <code>{item['trigger']}</code> — {item.get('reason', '')[:100]}")
    await message.reply_text(
        "<b>Warning filters</b>\n" + ("\n".join(entries) if entries else "No warning filters configured."),
        parse_mode=ParseMode.HTML,
    )


@aera.on_message(filters.group & filters.incoming & ~filters.service, group=6)
async def enforce_warn_filters(_, message: Message):
    user = message.from_user
    content = _trigger(message)
    if not user or user.is_bot or not content:
        return
    if await approval_store.find_one(
        {"chat_id": message.chat.id, "user_id": user.id},
        {"_id": 1},
    ):
        return
    configured = await warn_filters.find({"chat_id": message.chat.id}).limit(50).to_list(length=50)
    if not configured or await _admin_or_unverified(message.chat.id, user.id):
        return

    for item in configured:
        trigger = str(item.get("trigger", "")).casefold()
        if not trigger or trigger not in content:
            continue

        now = datetime.now(timezone.utc)
        cooldown_key = {"chat_id": message.chat.id, "user_id": user.id}
        try:
            cooldown = await warn_filter_cooldowns.update_one(
                {
                    **cooldown_key,
                    "$or": [
                        {"last_warn_at": {"$lte": now - timedelta(seconds=60)}},
                        {"last_warn_at": {"$exists": False}},
                    ],
                },
                {"$set": {"last_warn_at": now}},
                upsert=True,
            )
        except DuplicateKeyError:
            return
        if cooldown.matched_count == 0 and cooldown.upserted_id is None:
            return

        reason = str(item.get("reason") or f"Matched warning filter: {trigger}")[:300]
        await warnings.update_one(
            cooldown_key,
            {"$inc": {"count": 1}, "$push": {"history": {
                "reason": reason,
                "by": 0,
                "at": now,
                "source": "warn_filter",
            }}},
            upsert=True,
        )
        record = await warnings.find_one(cooldown_key) or {"count": 1}
        count = int(record.get("count", 1))
        try:
            await _log_action(
                message, "warn_filter", user.id, f"Trigger: {trigger}; warning {count}"
            )
        except Exception:
            pass
        settings = await group_settings.find_one({"_id": message.chat.id}) or {}
        try:
            limit = max(2, min(int(settings.get("warn_limit", 3)), 10))
        except (TypeError, ValueError):
            limit = 3

        if count >= limit and await _bot_can_restrict(message.chat.id):
            try:
                action = await _apply_warn_limit(message.chat.id, user.id, settings)
                await warnings.delete_one(cooldown_key)
                try:
                    await _log_action(message, f"warn_filter_{action}", user.id, reason)
                except Exception:
                    pass
                outcome = "kicked and may rejoin" if action == "kick" else "banned"
                await message.reply_text(
                    f"{user.first_name} reached {limit} warnings and was {outcome}.",
                    parse_mode=ParseMode.DISABLED,
                )
                return
            except RPCError:
                pass

        await message.reply_text(
            f"Warning {count}/{limit} for {user.first_name}. Reason: {reason}",
            parse_mode=ParseMode.DISABLED,
        )
        return


__all__ = ["add_warn_filter", "remove_warn_filter", "list_warn_filters", "enforce_warn_filters"]
