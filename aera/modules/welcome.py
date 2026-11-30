"""Configurable group welcome messages adapted for Aera.

Feature inspiration: GojoRobot (GPL-3.0). Adapted for BKL/Aera.
Placeholders: {first}, {mention}, {title}, {chat}
"""
from html import escape
from urllib.parse import urlparse

from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from aera import aera
from aera.database.aera import welcome as welcome_store


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


def _extract_media(source: Message):
    if not source:
        return None, None
    for kind in ("photo", "animation", "video", "document", "audio", "voice", "video_note", "sticker"):
        media = getattr(source, kind, None)
        if media:
            return kind, media.file_id
    return None, None


def _extract_buttons(source: Message):
    markup = getattr(source, "reply_markup", None) if source else None
    if not markup or not getattr(markup, "inline_keyboard", None):
        return []
    rows = []
    for row in markup.inline_keyboard[:8]:
        saved = []
        for button in row[:8]:
            url = getattr(button, "url", None)
            if url and urlparse(url).scheme in ("http", "https"):
                saved.append({"text": str(button.text or "Open")[:64], "url": url[:256]})
        if saved:
            rows.append(saved)
    return rows


def _build_keyboard(rows):
    keyboard = []
    for row in (rows or [])[:8]:
        buttons = [
            InlineKeyboardButton(text=item["text"], url=item["url"])
            for item in row[:8]
            if item.get("text") and item.get("url")
            and urlparse(item["url"]).scheme in ("http", "https")
        ]
        if buttons:
            keyboard.append(buttons)
    return InlineKeyboardMarkup(keyboard) if keyboard else None


def _template_from_command(message: Message):
    if len(message.command) > 1:
        return message.text.split(None, 1)[1].strip()
    source = message.reply_to_message
    return ((source.caption or source.text or "").strip() if source else "")


async def _send_configured(message: Message, user, doc, goodbye=False):
    prefix = "goodbye_" if goodbye else ""
    template_key = "goodbye_text" if goodbye else "text"
    template = doc.get(template_key) or (
        "Goodbye {mention}!" if goodbye else "Welcome {mention} to {title}!"
    )
    rendered = _render_template(template, user, message.chat.title or "this group")
    kind = doc.get(prefix + "media_kind")
    file_id = doc.get(prefix + "media_file_id")
    keyboard = _build_keyboard(doc.get(prefix + "buttons", []))
    senders = {
        "photo": aera.send_photo,
        "animation": aera.send_animation,
        "video": aera.send_video,
        "document": aera.send_document,
        "audio": aera.send_audio,
        "voice": aera.send_voice,
        "video_note": aera.send_video_note,
        "sticker": aera.send_sticker,
    }
    sender = senders.get(kind)
    if sender and file_id:
        kwargs = {
            "chat_id": message.chat.id,
            kind: file_id,
            "reply_to_message_id": message.id,
        }
        if kind not in ("video_note", "sticker"):
            kwargs["caption"] = rendered
            kwargs["parse_mode"] = ParseMode.HTML
        if keyboard:
            kwargs["reply_markup"] = keyboard
        await sender(**kwargs)
        if kind in ("video_note", "sticker"):
            await message.reply_text(
                rendered,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
        return
    await message.reply_text(
        rendered,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
        disable_web_page_preview=True,
    )


async def _bot_can_delete(chat_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, aera.me.id)
        if member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(member, "privileges", None)
        return bool(privileges and privileges.can_delete_messages)
    except RPCError:
        return False


async def _clean_service_message(message: Message, doc):
    if not doc.get("clean_service_messages") or not await _bot_can_delete(message.chat.id):
        return
    try:
        await message.delete()
    except RPCError:
        pass


async def _can_configure(message: Message) -> bool:
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        await message.reply_text("Only group admins can configure welcome messages.")
        return False
    return True


@aera.on_message(filters.command("setwelcome") & filters.group)
async def set_welcome(_, message: Message):
    if not await _can_configure(message):
        return
    template = _template_from_command(message)
    source = message.reply_to_message
    if not template:
        template = "Welcome {mention} to {title}!"
    if len(template) > 1000:
        return await message.reply_text("Welcome text must be 1000 characters or fewer.")
    kind, file_id = _extract_media(source)
    await welcome_store.update_one(
        {"_id": message.chat.id},
        {"$set": {
            "text": template,
            "media_kind": kind,
            "media_file_id": file_id,
            "buttons": _extract_buttons(source),
        }},
        upsert=True,
    )
    await message.reply_text("Welcome message saved.")


@aera.on_message(filters.command(["delwelcome", "resetwelcome"]) & filters.group)
async def delete_welcome(_, message: Message):
    if not await _can_configure(message):
        return
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$unset": {"text": "", "media_kind": "", "media_file_id": "", "buttons": ""}}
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
    template = _template_from_command(message)
    source = message.reply_to_message
    if not template:
        template = "Goodbye {mention}!"
    if len(template) > 1000:
        return await message.reply_text("Goodbye text must be 1000 characters or fewer.")
    kind, file_id = _extract_media(source)
    await welcome_store.update_one(
        {"_id": message.chat.id},
        {"$set": {
            "goodbye_text": template,
            "goodbye_media_kind": kind,
            "goodbye_media_file_id": file_id,
            "goodbye_buttons": _extract_buttons(source),
        }},
        upsert=True,
    )
    await message.reply_text("Goodbye message saved.")


@aera.on_message(filters.command(["delgoodbye", "resetgoodbye"]) & filters.group)
async def delete_goodbye(_, message: Message):
    if not await _can_configure(message):
        return
    await welcome_store.update_one(
        {"_id": message.chat.id}, {"$unset": {"goodbye_text": "", "goodbye_media_kind": "", "goodbye_media_file_id": "", "goodbye_buttons": ""}}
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


@aera.on_message(filters.command("cleanservice") & filters.group)
async def set_clean_service(_, message: Message):
    if not await _can_configure(message):
        return
    if len(message.command) < 2 or message.command[1].lower() not in ("on", "off"):
        doc = await welcome_store.find_one({"_id": message.chat.id}) or {}
        enabled = bool(doc.get("clean_service_messages", False))
        return await message.reply_text(
            f"Service-message cleanup is {'ON' if enabled else 'OFF'}. Use /cleanservice on|off."
        )
    enabled = message.command[1].lower() == "on"
    await welcome_store.update_one(
        {"_id": message.chat.id},
        {"$set": {"clean_service_messages": enabled}},
        upsert=True,
    )
    await message.reply_text(
        "Join/leave service messages will be cleaned when I have delete permission."
        if enabled else "Service-message cleanup disabled."
    )


@aera.on_message(filters.group & filters.new_chat_members, group=1)
async def greet_new_members(_, message: Message):
    doc = await welcome_store.find_one({"_id": message.chat.id}) or {}
    for user in message.new_chat_members:
        if user.is_bot:
            continue
        await _send_configured(message, user, doc, goodbye=False)
    await _clean_service_message(message, doc)


@aera.on_message(filters.group & filters.left_chat_member, group=1)
async def goodbye_member(_, message: Message):
    user = message.left_chat_member
    if not user or user.is_bot:
        return
    doc = await welcome_store.find_one({"_id": message.chat.id}) or {}
    if doc.get("goodbye_text") or doc.get("goodbye_media_file_id"):
        await _send_configured(message, user, doc, goodbye=True)
    await _clean_service_message(message, doc)


__all__ = [
    "set_welcome", "delete_welcome", "show_welcome", "greet_new_members",
    "set_goodbye", "delete_goodbye", "show_goodbye", "goodbye_member", "set_clean_service",
]
