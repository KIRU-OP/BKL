"""MongoDB-backed group sticker blacklist."""
from datetime import datetime, timezone
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from aera import aera
from aera.database.aera import blacklisted_stickers as sticker_store, approvals as approval_store

async def _admin(chat_id, user_id):
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


async def _admin_or_unverified(chat_id, user_id):
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        # Never apply automatic restrictions when admin status is unknown.
        return True


async def _bot_can_delete(chat_id):
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(privileges and privileges.can_delete_messages)
    except RPCError:
        return False

@aera.on_message(filters.command("blackliststicker") & filters.group)
async def blacklist_sticker(_, message):
    if not message.from_user or not await _admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can manage sticker blacklist entries.")
    source = message.reply_to_message
    if not source or not source.sticker:
        return await message.reply_text("Reply to a sticker with /blackliststicker.")
    sticker = source.sticker
    await sticker_store.update_one(
        {"chat_id": message.chat.id, "file_unique_id": sticker.file_unique_id},
        {"$set": {"file_id": sticker.file_id, "added_by": message.from_user.id, "created_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    await message.reply_text("Sticker added to this group blacklist.")

@aera.on_message(filters.command("listblacklistedstickers") & filters.group)
async def list_blacklisted_stickers(_, message):
    if not message.from_user or not await _admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can view sticker blacklist entries.")
    entries = []
    async for item in sticker_store.find({"chat_id": message.chat.id}).sort("created_at", -1).limit(100):
        entries.append(f"• {item.get('file_unique_id', 'unknown')}")
    await message.reply_text(
        "Blacklisted stickers:\\n" + ("\\n".join(entries) if entries else "None")
    )


@aera.on_message(filters.command("unblackliststicker") & filters.group)
async def unblacklist_sticker(_, message):
    if not message.from_user or not await _admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can manage sticker blacklist entries.")
    source = message.reply_to_message
    if not source or not source.sticker:
        return await message.reply_text("Reply to a sticker with /unblackliststicker.")
    result = await sticker_store.delete_one(
        {"chat_id": message.chat.id, "file_unique_id": source.sticker.file_unique_id}
    )
    await message.reply_text("Sticker removed." if result.deleted_count else "Sticker was not blacklisted.")

@aera.on_message(filters.group & filters.sticker, group=1)
async def enforce_sticker_blacklist(_, message):
    if not message.from_user or await _admin_or_unverified(message.chat.id, message.from_user.id):
        return
    if await approval_store.find_one(
        {"chat_id": message.chat.id, "user_id": message.from_user.id},
        {"_id": 1},
    ):
        return
    found = await sticker_store.find_one(
        {"chat_id": message.chat.id, "file_unique_id": message.sticker.file_unique_id}
    )
    if not found or not await _bot_can_delete(message.chat.id):
        return
    try:
        await message.delete()
    except RPCError:
        pass

__all__ = ["blacklist_sticker", "unblacklist_sticker", "list_blacklisted_stickers", "enforce_sticker_blacklist"]