"""Permission-checked plain-text echo command for group administrators."""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (
            ChatMemberStatus.OWNER,
            ChatMemberStatus.ADMINISTRATOR,
        )
    except RPCError:
        return False


async def _bot_can_delete(chat_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(privileges and privileges.can_delete_messages)
    except RPCError:
        return False


@aera.on_message(filters.command("echo") & filters.group)
async def echo(_, message: Message):
    if not message.from_user or not await _is_admin(
        message.chat.id, message.from_user.id
    ):
        return await message.reply_text("Only group admins can use /echo.")

    text = " ".join(message.command[1:]).strip()
    if not text and message.reply_to_message:
        text = (
            message.reply_to_message.text
            or message.reply_to_message.caption
            or ""
        ).strip()
    if not text:
        return await message.reply_text(
            "Usage: /echo text (or reply to a text/media message with /echo)"
        )
    if len(text) > 4000:
        return await message.reply_text("Echo text must be 4000 characters or fewer.")

    await message.reply_text(
        text,
        parse_mode=ParseMode.DISABLED,
        disable_web_page_preview=True,
    )
    if await _bot_can_delete(message.chat.id):
        try:
            await message.delete()
        except RPCError:
            pass


__all__ = ["echo"]
