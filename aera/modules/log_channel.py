"""Group moderation event logging configuration backed by MongoDB."""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import RPCError
from aera import aera
from aera.database.aera import group_settings

async def _admin(message):
    if not message.from_user:
        return False
    try:
        member = await aera.get_chat_member(message.chat.id, message.from_user.id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False

@aera.on_message(filters.command("setlog") & filters.group)
async def set_log_channel(_, message):
    if not await _admin(message):
        return await message.reply_text("Only group admins can configure the log channel.")
    if len(message.command) < 2:
        return await message.reply_text("Usage: /setlog channel_id")
    try:
        channel_id = int(message.command[1])
        channel = await aera.get_chat(channel_id)
        if channel.type != ChatType.CHANNEL:
            return await message.reply_text("Please provide a broadcast channel ID.")
        await aera.send_message(channel_id, f"Aera moderation logs connected for {message.chat.title or message.chat.id}.")
        await group_settings.update_one(
            {"_id": message.chat.id}, {"$set": {"log_channel": channel_id}}, upsert=True
        )
        await message.reply_text("Log channel connected successfully.")
    except (ValueError, RPCError) as exc:
        await message.reply_text(f"Could not connect the log channel: {exc}")

@aera.on_message(filters.command("unsetlog") & filters.group)
async def unset_log_channel(_, message):
    if not await _admin(message):
        return await message.reply_text("Only group admins can configure the log channel.")
    await group_settings.update_one({"_id": message.chat.id}, {"$unset": {"log_channel": ""}})
    await message.reply_text("Log channel disconnected.")

@aera.on_message(filters.command("logchannel") & filters.group)
async def show_log_channel(_, message):
    if not await _admin(message):
        return await message.reply_text("Only group admins can view the log channel.")
    config = await group_settings.find_one({"_id": message.chat.id}) or {}
    channel_id = config.get("log_channel")
    if not channel_id:
        last_error = config.get("log_channel_last_error")
        suffix = f"\nPrevious channel was cleared after {last_error}." if last_error else ""
        return await message.reply_text("No log channel is configured." + suffix)
    try:
        channel = await aera.get_chat(int(channel_id))
        member = await aera.get_chat_member(int(channel_id), aera.me.id)
        privileges = getattr(member, "privileges", None)
        can_post = (
            member.status == ChatMemberStatus.OWNER
            or (
                member.status == ChatMemberStatus.ADMINISTRATOR
                and bool(privileges and getattr(privileges, "can_post_messages", False))
            )
        )
        title = channel.title or str(channel_id)
        state = "ready to receive logs" if can_post else "bot lacks channel posting rights"
        await message.reply_text(f"Log channel: {title} ({channel_id})\nStatus: {state}")
    except RPCError:
        await message.reply_text(
            f"Saved log channel: {channel_id}\n"
            "Telegram could not verify access. Re-add the bot with posting rights or use /setlog again."
        )

__all__ = ["set_log_channel", "unset_log_channel", "show_log_channel"]