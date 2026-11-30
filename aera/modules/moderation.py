"""Group moderation commands adapted for Aera's Pyrogram 2.x + MongoDB runtime.

Feature inspiration: GojoRobot (GPL-3.0). Adapted for BKL/Aera.
"""
from datetime import datetime, timedelta, timezone
import re

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from pyrogram.types import ChatPermissions, Message

from aera import LOGGER, aera
from aera.database.aera import warnings as warn_store, action_logs as action_logs_store, group_settings


async def _log_action(message: Message, action: str, target_id: int, details: str = ""):
    await action_logs_store.insert_one({
        "chat_id": message.chat.id,
        "actor_id": message.from_user.id if message.from_user else 0,
        "target_user_id": target_id,
        "action": action,
        "details": details[:500],
        "created_at": datetime.now(timezone.utc),
    })
    config = await group_settings.find_one({"_id": message.chat.id}) or {}
    log_channel = config.get("log_channel")
    if log_channel:
        try:
            await aera.send_message(
                int(log_channel),
                f"Aera moderation log\nChat: {message.chat.title or message.chat.id} ({message.chat.id})\n"
                f"Action: {action}\nActor: {message.from_user.id if message.from_user else 0}\n"
                f"Target: {target_id}\nDetails: {details[:500]}",
            )
        except RPCError as exc:
            # A permanently inaccessible channel should not poison every
            # future moderation action. Keep transient failures configured.
            permanent_channel_errors = {
                "ChatWriteForbidden",
                "ChannelPrivate",
                "PeerIdInvalid",
                "ChatAdminRequired",
                "UserBannedInChannel",
            }
            if exc.__class__.__name__ in permanent_channel_errors:
                await group_settings.update_one(
                    {"_id": message.chat.id},
                    {
                        "$unset": {"log_channel": ""},
                        "$set": {
                            "log_channel_last_error": exc.__class__.__name__,
                            "log_channel_last_error_at": datetime.now(timezone.utc),
                        },
                    },
                )
                LOGGER.warning(
                    "Cleared inaccessible moderation log channel for group %s (%s)",
                    message.chat.id,
                    exc.__class__.__name__,
                )


async def _admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


def _warn_strength(settings) -> str:
    return "soft" if settings.get("warn_strength") == "soft" else "strong"


async def _apply_warn_limit(chat_id: int, target_id: int, settings) -> str:
    await aera.ban_chat_member(chat_id, target_id)
    if _warn_strength(settings) == "soft":
        await aera.unban_chat_member(chat_id, target_id)
        return "kick"
    return "ban"


def _warn_limit(settings) -> int:
    try:
        return max(2, min(int(settings.get("warn_limit", 3)), 10))
    except (TypeError, ValueError):
        return 3


_DURATION_TOKEN = re.compile(r"(\d+)([mhd])", re.IGNORECASE)


def _duration_minutes(value: str):
    raw = (value or "").strip()
    if not raw:
        return None
    if raw.isdigit():
        total = int(raw)
    else:
        matches = list(_DURATION_TOKEN.finditer(raw))
        if not matches or "".join(match.group(0) for match in matches).lower() != raw.lower():
            return None
        multipliers = {"m": 1, "h": 60, "d": 1440}
        total = sum(int(match.group(1)) * multipliers[match.group(2).lower()] for match in matches)
    return total if 1 <= total <= 10080 else None


async def _target(message: Message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if len(message.command) > 1:
        raw = message.command[1].strip()
        try:
            return await aera.get_users(int(raw))
        except (ValueError, RPCError):
            try:
                return await aera.get_users(raw)
            except RPCError:
                return None
    return None


async def _authorized(message: Message, required_right: str = "") -> bool:
    """Require an admin actor and verify both actor and bot have the action right."""
    if not message.from_user:
        await message.reply_text("Only group admins can use this command.")
        return False
    try:
        actor = await aera.get_chat_member(message.chat.id, message.from_user.id)
        bot_member = await aera.get_chat_member(message.chat.id, aera.me.id)
    except RPCError:
        await message.reply_text("I couldn't verify administrator permissions.")
        return False

    if actor.status not in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
        await message.reply_text("Only group admins can use this command.")
        return False
    if bot_member.status not in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
        await message.reply_text("I need administrator rights to do that.")
        return False

    if required_right:
        actor_ok = actor.status == ChatMemberStatus.OWNER or bool(
            getattr(getattr(actor, "privileges", None), required_right, False)
        )
        bot_ok = bot_member.status == ChatMemberStatus.OWNER or bool(
            getattr(getattr(bot_member, "privileges", None), required_right, False)
        )
        if not actor_ok:
            await message.reply_text(f"You need the {required_right.replace('_', ' ')} permission.")
            return False
        if not bot_ok:
            await message.reply_text(f"I need the {required_right.replace('_', ' ')} permission.")
            return False
    return True


async def _valid_target(message: Message, target):
    if not target:
        await message.reply_text("Reply to a user's message or provide their numeric user ID.")
        return False
    if target.is_bot and target.id == aera.me.id:
        await message.reply_text("I can't moderate myself.")
        return False
    if await _admin(message.chat.id, target.id):
        await message.reply_text("I can't moderate a group administrator.")
        return False
    return True


@aera.on_message(filters.command(["ban", "sban"]) & filters.group)
async def ban_user(_, message: Message):
    silent = message.command[0].lower() == "sban"
    if not await _authorized(message, "can_restrict_members"):
        return
    if silent and not await _authorized(message, "can_delete_messages"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    try:
        await aera.ban_chat_member(message.chat.id, target.id)
        await _log_action(message, "ban", target.id)
        if silent:
            if not await _can_delete(message):
                return await message.reply_text("I need Delete Messages permission for /sban.")
            ids = [message.id]
            if message.reply_to_message:
                ids.append(message.reply_to_message.id)
            try:
                await aera.delete_messages(message.chat.id, ids)
            except RPCError:
                return await message.reply_text(
                    f"Banned {target.mention}, but I couldn't delete the command/replied message."
                )
            return
        await message.reply_text(f"Banned {target.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Ban failed: {exc}")


@aera.on_message(filters.command("unban") & filters.group)
async def unban_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not target:
        return await message.reply_text("Provide a user ID: /unban 123456")
    try:
        await aera.unban_chat_member(message.chat.id, target.id, only_if_banned=True)
        await _log_action(message, "unban", target.id)
        await message.reply_text(f"Unbanned {target.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Unban failed: {exc}")


@aera.on_message(filters.command("kick") & filters.group)
async def kick_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    try:
        await aera.ban_chat_member(message.chat.id, target.id)
        await aera.unban_chat_member(message.chat.id, target.id)
        await _log_action(message, "kick", target.id)
        await message.reply_text(f"Kicked {target.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Kick failed: {exc}")


@aera.on_message(filters.command("mute") & filters.group)
async def mute_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    duration = 60
    duration_arg = message.command[1] if message.reply_to_message and len(message.command) > 1 else (message.command[2] if len(message.command) > 2 else "")
    if duration_arg:
        duration = _duration_minutes(duration_arg)
        if duration is None:
            return await message.reply_text("Usage: /mute [user_id] [30m|2h|1d] (maximum 7 days)")
    try:
        await aera.restrict_chat_member(
            message.chat.id, target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=datetime.now(timezone.utc) + timedelta(minutes=duration),
        )
        await _log_action(message, "mute", target.id, f"{duration} minutes")
        await message.reply_text(f"Muted {target.mention} for {duration} minute(s).")
    except RPCError as exc:
        await message.reply_text(f"Mute failed: {exc}")


@aera.on_message(filters.command("unmute") & filters.group)
async def unmute_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    try:
        await aera.restrict_chat_member(
            message.chat.id, target.id,
            permissions=ChatPermissions(can_send_messages=True, can_send_media_messages=True,
                                         can_send_other_messages=True, can_add_web_page_previews=True),
        )
        await _log_action(message, "unmute", target.id)
        await message.reply_text(f"Unmuted {target.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Unmute failed: {exc}")


@aera.on_message(filters.command("warn") & filters.group)
async def warn_user(_, message: Message):
    if not await _authorized(message):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    reason = (" ".join(message.command[1:]) if message.reply_to_message else " ".join(message.command[2:])) or "No reason provided"
    key = {"chat_id": message.chat.id, "user_id": target.id}
    await warn_store.update_one(
        key,
        {"$inc": {"count": 1}, "$push": {"history": {
            "reason": reason[:300], "by": message.from_user.id,
            "at": datetime.now(timezone.utc),
        }}},
        upsert=True,
    )
    await _log_action(message, "warn", target.id, reason[:300])
    record = await warn_store.find_one(key) or {"count": 1}
    count = int(record.get("count", 1))
    settings = await group_settings.find_one({"_id": message.chat.id}) or {}
    limit = _warn_limit(settings)
    if count >= limit:
        # A warning is still recorded without restrict-members permission,
        # but the automatic ban must never be attempted without both rights.
        if not await _authorized(message, "can_restrict_members"):
            return
        try:
            action = await _apply_warn_limit(message.chat.id, target.id, settings)
            await warn_store.delete_one(key)
            await _log_action(message, f"warn_{action}", target.id, f"Reached {limit} warnings")
            if action == "kick":
                return await message.reply_text(
                    f"{target.mention} reached {limit} warnings and was kicked; they may rejoin."
                )
            return await message.reply_text(
                f"{target.mention} reached {limit} warnings and was banned."
            )
        except RPCError as exc:
            return await message.reply_text(
                f"Warning {count}/{limit} recorded; automatic action failed: {exc}"
            )
    await message.reply_text(f"Warning {count}/{limit} for {target.mention}. Reason: {reason[:300]}")


@aera.on_message(filters.command(["warns", "resetwarns"]) & filters.group)
async def manage_warns(_, message: Message):
    if not await _authorized(message):
        return
    target = await _target(message)
    if not target:
        return await message.reply_text("Reply to a user or provide a numeric user ID.")
    key = {"chat_id": message.chat.id, "user_id": target.id}
    if message.command[0].lower() == "resetwarns":
        await warn_store.delete_one(key)
        await _log_action(message, "resetwarns", target.id)
        return await message.reply_text(f"Warnings reset for {target.mention}.")
    record = await warn_store.find_one(key) or {}
    settings = await group_settings.find_one({"_id": message.chat.id}) or {}
    limit = max(2, min(int(settings.get("warn_limit", 3)), 10))
    await message.reply_text(f"{target.mention} has {int(record.get('count', 0))}/{limit} warnings.")


async def _can_delete(message: Message) -> bool:
    """Check that the bot has the Telegram permission required for deletion."""
    try:
        member = await aera.get_chat_member(message.chat.id, aera.me.id)
        privileges = getattr(member, "privileges", None)
        return (
            member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
            and (member.status == ChatMemberStatus.OWNER
                 or bool(getattr(privileges, "can_delete_messages", False)))
        )
    except RPCError:
        return False


@aera.on_message(filters.command("del") & filters.group)
async def delete_replied_message(_, message: Message):
    if not await _authorized(message, "can_delete_messages"):
        return
    if not await _can_delete(message):
        return await message.reply_text("I need the Delete Messages admin permission.")
    if not message.reply_to_message:
        return await message.reply_text("Reply to the message you want me to delete.")
    try:
        await aera.delete_messages(message.chat.id, [message.reply_to_message.id, message.id])
    except RPCError as exc:
        await message.reply_text(f"Delete failed: {exc}")


@aera.on_message(filters.command("purge") & filters.group)
async def purge_replied_messages(_, message: Message):
    if not await _authorized(message, "can_delete_messages"):
        return
    if not await _can_delete(message):
        return await message.reply_text("I need the Delete Messages admin permission.")
    if not message.reply_to_message:
        return await message.reply_text("Reply to the oldest message to purge.")
    limit = 100
    if len(message.command) > 1:
        try:
            limit = max(1, min(int(message.command[1]), 100))
        except ValueError:
            return await message.reply_text("Usage: /purge [count] (maximum 100)")
    first_id = message.reply_to_message.id
    last_id = message.id
    if last_id < first_id:
        return await message.reply_text("Invalid message range.")
    start_id = max(first_id, last_id - limit + 1)
    message_ids = list(range(start_id, last_id + 1))
    try:
        await aera.delete_messages(message.chat.id, message_ids)
        await aera.send_message(
            message.chat.id,
            f"Deleted {len(message_ids)} message(s)."
            + (" (100-message limit applied)" if start_id > first_id else ""),
        )
        await _log_action(message, "purge", 0, f"{len(message_ids)} messages")
    except RPCError as exc:
        await message.reply_text(f"Purge failed: {exc}")




@aera.on_message(filters.command(["strongwarn", "warnstrength"]) & filters.group)
async def set_warn_strength(_, message: Message):
    if not await _authorized(message):
        return
    if len(message.command) < 2:
        settings = await group_settings.find_one({"_id": message.chat.id}) or {}
        strength = _warn_strength(settings)
        return await message.reply_text(
            f"Warning strength: {'BAN' if strength == 'strong' else 'KICK'}. "
            "Use /strongwarn on|off."
        )
    value = message.command[1].lower()
    if value not in ("on", "yes", "off", "no"):
        return await message.reply_text("Usage: /strongwarn on|off")
    strength = "strong" if value in ("on", "yes") else "soft"
    await group_settings.update_one(
        {"_id": message.chat.id},
        {"$set": {"warn_strength": strength}},
        upsert=True,
    )
    await _log_action(message, "warn_strength", 0, strength)
    await message.reply_text(
        "Warnings at the limit will ban users."
        if strength == "strong"
        else "Warnings at the limit will kick users; they can rejoin."
    )


@aera.on_message(filters.command("setwarnlimit") & filters.group)
async def set_warn_limit(_, message: Message):
    if not await _authorized(message):
        return
    if len(message.command) < 2:
        return await message.reply_text("Usage: /setwarnlimit 2-10")
    try:
        limit = int(message.command[1])
        if not 2 <= limit <= 10:
            raise ValueError
    except ValueError:
        return await message.reply_text("Warning limit must be between 2 and 10.")
    await group_settings.update_one({"_id": message.chat.id}, {"$set": {"warn_limit": limit}}, upsert=True)
    await _log_action(message, "setwarnlimit", 0, str(limit))
    await message.reply_text(f"Warning limit set to {limit}. Reaching this limit triggers a ban.")
@aera.on_message(filters.command(["tempban", "tban"]) & filters.group)
async def temp_ban_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    duration_arg = message.command[1] if message.reply_to_message and len(message.command) > 1 else (message.command[2] if len(message.command) > 2 else "")
    duration = _duration_minutes(duration_arg)
    if duration is None:
        return await message.reply_text("Usage: reply /tban [30m|2h|1d] OR /tban [user_id] [duration] (max 7 days)")
    try:
        until = datetime.now(timezone.utc) + timedelta(minutes=duration)
        await aera.ban_chat_member(message.chat.id, target.id, until_date=until)
        await _log_action(message, "tempban", target.id, f"{duration} minutes")
        await message.reply_text(f"Temporarily banned {target.mention} for {duration} minute(s).")
    except RPCError as exc:
        await message.reply_text(f"Temporary ban failed: {exc}")


@aera.on_message(filters.command(["tempmute", "tmute"]) & filters.group)
async def temp_mute_user(_, message: Message):
    if not await _authorized(message, "can_restrict_members"):
        return
    target = await _target(message)
    if not await _valid_target(message, target):
        return
    duration_arg = message.command[1] if message.reply_to_message and len(message.command) > 1 else (message.command[2] if len(message.command) > 2 else "")
    duration = _duration_minutes(duration_arg)
    if duration is None:
        return await message.reply_text("Usage: reply /tmute [30m|2h|1d] OR /tmute [user_id] [duration] (max 7 days)")
    try:
        until = datetime.now(timezone.utc) + timedelta(minutes=duration)
        await aera.restrict_chat_member(
            message.chat.id, target.id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=until,
        )
        await _log_action(message, "tempmute", target.id, f"{duration} minutes")
        await message.reply_text(f"Temporarily muted {target.mention} for {duration} minute(s).")
    except RPCError as exc:
        await message.reply_text(f"Temporary mute failed: {exc}")

__all__ = [
    "ban_user", "unban_user", "kick_user", "mute_user", "unmute_user",
    "warn_user", "manage_warns", "delete_replied_message", "purge_replied_messages",
    "temp_ban_user", "temp_mute_user", "set_warn_limit", "set_warn_strength",
]
