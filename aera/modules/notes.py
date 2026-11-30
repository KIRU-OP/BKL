"""MongoDB-backed group notes, adapted for Aera's Pyrogram 2.x runtime.

Feature inspiration: GojoRobot (GPL-3.0). Adapted for BKL/Aera.
"""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from urllib.parse import urlparse

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from aera import aera
from aera.database.aera import notes as notes_store


async def _is_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False


async def _require_admin(message: Message) -> bool:
    if not message.from_user or not await _is_admin(message.chat.id, message.from_user.id):
        await message.reply_text("Only group admins can add or delete notes.")
        return False
    return True


def _extract_url_buttons(source: Message):
    markup = source.reply_markup
    if not markup or not getattr(markup, "inline_keyboard", None):
        return []
    rows = []
    for row in markup.inline_keyboard[:8]:
        saved = []
        for button in row[:8]:
            url = getattr(button, "url", None)
            if not url or urlparse(url).scheme not in ("http", "https"):
                continue
            saved.append({"text": str(button.text or "Open")[:64], "url": url[:256]})
        if saved:
            rows.append(saved)
    return rows


def _build_url_keyboard(rows):
    if not rows:
        return None
    keyboard = []
    for row in rows[:8]:
        buttons = [
            InlineKeyboardButton(text=item["text"], url=item["url"])
            for item in row[:8]
            if item.get("text") and item.get("url")
            and urlparse(item["url"]).scheme in ("http", "https")
        ]
        if buttons:
            keyboard.append(buttons)
    return InlineKeyboardMarkup(keyboard) if keyboard else None


def _note_payload(source: Message):
    text = (source.text or source.caption or "").strip()
    for kind in (
        "photo", "animation", "video", "document", "audio",
        "voice", "video_note", "sticker",
    ):
        media = getattr(source, kind, None)
        if media:
            return {
                "text": text,
                "media_kind": kind,
                "file_id": media.file_id,
                "file_name": getattr(media, "file_name", None),
                "buttons": _extract_url_buttons(source),
            }
    if text:
        return {"text": text, "media_kind": None, "file_id": None, "file_name": None, "buttons": _extract_url_buttons(source)}
    return None


@aera.on_message(filters.command("save") & filters.group)
async def save_note(_, message: Message):
    if not await _require_admin(message):
        return
    if len(message.command) < 2:
        return await message.reply_text(
            "Usage: /save note_name text OR reply to media/text with /save note_name"
        )
    name = message.command[1].lower().strip()
    if not name.replace("_", "").isalnum():
        return await message.reply_text("Note name may contain only letters, numbers, and underscores.")

    if message.reply_to_message:
        payload = _note_payload(message.reply_to_message)
        if not payload:
            return await message.reply_text("The replied message has no supported text or media.")
    else:
        if len(message.command) < 3:
            return await message.reply_text("Add note text or reply to a message containing media/text.")
        payload = {
            "text": message.text.split(None, 2)[2].strip(),
            "media_kind": None,
            "file_id": None,
            "file_name": None,
            "buttons": [],
        }

    if len(payload["text"]) > 4000:
        return await message.reply_text("Note text/caption must be 4000 characters or fewer.")
    await notes_store.update_one(
        {"chat_id": message.chat.id, "name": name},
        {"$set": {
            **payload,
            "created_by": message.from_user.id,
        }},
        upsert=True,
    )
    await message.reply_text(f"Saved note: {name}")


@aera.on_message(filters.command("get") & filters.group)
async def get_note(_, message: Message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /get note_name")
    name = message.command[1].lower().strip()
    note = await notes_store.find_one({"chat_id": message.chat.id, "name": name})
    if not note:
        return await message.reply_text(f"No note named '{name}' was found.")

    kind = note.get("media_kind")
    file_id = note.get("file_id")
    if kind and file_id:
        sender = {
            "photo": aera.send_photo,
            "animation": aera.send_animation,
            "video": aera.send_video,
            "document": aera.send_document,
            "audio": aera.send_audio,
            "voice": aera.send_voice,
            "video_note": aera.send_video_note,
            "sticker": aera.send_sticker,
        }.get(kind)
        if not sender:
            return await message.reply_text("This saved note uses an unsupported media type.")
        kwargs = {"chat_id": message.chat.id, kind: file_id, "reply_to_message_id": message.id}
        keyboard = _build_url_keyboard(note.get("buttons", []))
        if keyboard:
            kwargs["reply_markup"] = keyboard
        if note.get("text") and kind not in ("sticker", "video_note"):
            kwargs["caption"] = note["text"][:1024]
        return await sender(**kwargs)

    await message.reply_text(
        note["text"],
        reply_markup=_build_url_keyboard(note.get("buttons", [])),
        disable_web_page_preview=True,
    )


@aera.on_message(filters.command("clear") & filters.group)
async def clear_note(_, message: Message):
    if not await _require_admin(message):
        return
    if len(message.command) < 2:
        return await message.reply_text("Usage: /clear note_name")
    name = message.command[1].lower().strip()
    result = await notes_store.delete_one({"chat_id": message.chat.id, "name": name})
    await message.reply_text("Note deleted." if result.deleted_count else "That note does not exist.")


@aera.on_message(filters.command("removeallnotes") & filters.group)
async def remove_all_notes(_, message: Message):
    if not message.from_user:
        return await message.reply_text("Only the group owner can remove all notes.")
    try:
        member = await aera.get_chat_member(message.chat.id, message.from_user.id)
    except RPCError:
        return await message.reply_text("I couldn't verify the group owner's identity.")
    if member.status != ChatMemberStatus.OWNER:
        return await message.reply_text("Only the group owner can remove all notes.")
    if len(message.command) < 2 or message.command[1].lower() != "confirm":
        count = await notes_store.count_documents({"chat_id": message.chat.id})
        return await message.reply_text(
            f"This will permanently remove {count} notes. "
            "To confirm, send /removeallnotes confirm."
        )
    result = await notes_store.delete_many({"chat_id": message.chat.id})
    await message.reply_text(f"Removed {result.deleted_count} notes.")


@aera.on_message(filters.command("notes") & filters.group)
async def list_notes(_, message: Message):
    cursor = notes_store.find({"chat_id": message.chat.id}, {"name": 1}).sort("name", 1)
    names = [doc["name"] async for doc in cursor]
    if not names:
        return await message.reply_text("This group has no saved notes.")
    await message.reply_text("Saved notes:\n" + "\n".join(f"• {name}" for name in names))


__all__ = ["save_note", "get_note", "clear_note", "list_notes"]
