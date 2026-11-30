"""Configurable group welcome messages adapted for Aera.

Feature inspiration: GojoRobot (GPL-3.0). Adapted for BKL/Aera.
Placeholders: {first}, {mention}, {title}, {chat}
"""
from html import escape

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera
from aera.database.aera import welcome as welcome_store


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


async def _can_configure(message: Message) -> bool:
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        await message.reply_text("Only group admins can configure welcome messages.")
        return False
    return True


@aera.on_message(filters.command("setwelcome") & filters.group)
async def set_welcome(_, message: Message):
    if not await _can_configure(message):
        return
    template = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not template:
        return await message.reply_text(
            "Usage: /setwelcome Welcome {mention} to {title}!\n"
            "Placeholders: {first}, {mention}, {title}, {chat}"
        )
    if len(template) > 1000:
        return await message.reply_text("Welcome text must be 1000 characters or fewer.")
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$set": {"text": template}}, upsert=True
    )
    await message.reply_text("Welcome message saved.")


@aera.on_message(filters.command(["delwelcome", "resetwelcome"]) & filters.group)
async def delete_welcome(_, message: Message):
    if not await _can_configure(message):
        return
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$unset": {"text": ""}}
    )
    await message.reply_text("Welcome message disabled.")


@aera.on_message(filters.command("welcome") & filters.group)
async def show_welcome(_, message: Message):
    doc = await welcome_store.find_one({"_id": message.chat.id})
    template = doc.get("text") if doc else None
    if not template:
        return await message.reply_text("No custom welcome message is configured.")
    await message.reply_text(f"Current welcome message:\n{template}")


@aera.on_message(filters.command("setgoodbye") & filters.group)
async def set_goodbye(_, message: Message):
    if not await _can_configure(message):
        return
    template = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not template:
        return await message.reply_text(
            "Usage: /setgoodbye Goodbye {mention}!\n"
            "Placeholders: {first}, {mention}, {title}, {chat}"
        )
    if len(template) > 1000:
        return await message.reply_text("Goodbye text must be 1000 characters or fewer.")
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$set": {"goodbye_text": template}}, upsert=True
    )
    await message.reply_text("Goodbye message saved.")


@aera.on_message(filters.command(["delgoodbye", "resetgoodbye"]) & filters.group)
async def delete_goodbye(_, message: Message):
    if not await _can_configure(message):
        return
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$unset": {"goodbye_text": ""}}
    )
    await message.reply_text("Goodbye message disabled.")


@aera.on_message(filters.command("goodbye") & filters.group)
async def show_goodbye(_, message: Message):
    doc = await welcome_store.find_one({"_id": message.chat.id}) or {}
    template = doc.get("goodbye_text")
    if not template:
        return await message.reply_text("No custom goodbye message is configured.")
    await message.reply_text(f"Current goodbye message:\n{template}")


def _render_template(template: str, user, chat_title: str) -> str:
    first = escape(user.first_name or "there")
    mention = f'<a href="tg://user?id={user.id}">{first}</a>'
    title = escape(chat_title or "this group")
    return (
        template.replace("{first}", first)
        .replace("{mention}", mention)
        .replace("{title}", title)
        .replace("{chat}", title)
    )


@aera.on_message(filters.group & filters.new_chat_members, group=1)
async def greet_new_members(_, message: Message):
    doc = await welcome_store.find_one({"_id": message.chat.id})
    template = doc.get("text") if doc else None
    if not template:
        template = "Welcome {mention} to {title}!"
    for user in message.new_chat_members:
        if user.is_bot:
            continue
        rendered = _render_template(template, user, message.chat.title or "this group")
        await message.reply_text(
            rendered, parse_mode=ParseMode.HTML, disable_web_page_preview=True
        )


@aera.on_message(filters.group & filters.left_chat_member, group=1)
async def goodbye_member(_, message: Message):
    user = message.left_chat_member
    if not user or user.is_bot:
        return
    doc = await welcome_store.find_one({"_id": message.chat.id}) or {}
    template = doc.get("goodbye_text")
    if not template:
        return
    rendered = _render_template(template, user, message.chat.title or "this group")
    await message.reply_text(
        rendered, parse_mode=ParseMode.HTML, disable_web_page_preview=True
    )


__all__ = [
    "set_welcome", "delete_welcome", "show_welcome", "greet_new_members",
    "set_goodbye", "delete_goodbye", "show_goodbye", "goodbye_member",
]
