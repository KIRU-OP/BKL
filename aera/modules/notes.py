"""MongoDB-backed group notes, adapted for Aera's Pyrogram 2.x runtime.

Feature inspiration: GojoRobot (GPL-3.0). Adapted for BKL/Aera.
"""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera
from aera.database.gojo import notes as notes_store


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


@aera.on_message(filters.command("save") & filters.group)
async def save_note(_, message: Message):
    if not await _require_admin(message):
        return
    if len(message.command) < 3:
        return await message.reply_text("Usage: /save note_name note content")
    name = message.command[1].lower().strip()
    value = message.text.split(None, 2)[2].strip()
    if not name.replace("_", "").isalnum():
        return await message.reply_text("Note name may contain only letters, numbers, and underscores.")
    if len(value) > 4000:
        return await message.reply_text("Note content must be 4000 characters or fewer.")
    await notes_store.update_one(
        {"chat_id": message.chat.id, "name": name},
        {"$set": {"text": value, "created_by": message.from_user.id}},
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
    await message.reply_text(note["text"], disable_web_page_preview=True)


@aera.on_message(filters.command("clear") & filters.group)
async def clear_note(_, message: Message):
    if not await _require_admin(message):
        return
    if len(message.command) < 2:
        return await message.reply_text("Usage: /clear note_name")
    name = message.command[1].lower().strip()
    result = await notes_store.delete_one({"chat_id": message.chat.id, "name": name})
    await message.reply_text("Note deleted." if result.deleted_count else "That note does not exist.")


@aera.on_message(filters.command("notes") & filters.group)
async def list_notes(_, message: Message):
    cursor = notes_store.find({"chat_id": message.chat.id}, {"name": 1}).sort("name", 1)
    names = [doc["name"] async for doc in cursor]
    if not names:
        return await message.reply_text("This group has no saved notes.")
    await message.reply_text("Saved notes:\n" + "\n".join(f"• {name}" for name in names))


__all__ = ["save_note", "get_note", "clear_note", "list_notes"]
