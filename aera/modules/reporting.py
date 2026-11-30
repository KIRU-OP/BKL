"""Per-user and per-group reporting preferences backed by MongoDB."""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatType
from pyrogram.errors import RPCError
from pyrogram.types import Message

from aera import aera
from aera.database.aera import report_chat_settings, report_user_settings


async def _is_group_admin(chat_id: int, user_id: int) -> bool:
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (
            ChatMemberStatus.OWNER,
            ChatMemberStatus.ADMINISTRATOR,
        )
    except RPCError:
        return False


@aera.on_message(filters.command("reporting") & (filters.private | filters.group))
async def reporting_settings(_, message: Message):
    if not message.from_user:
        return
    enabled = None
    if len(message.command) > 1:
        value = message.command[1].lower()
        if value not in ("on", "yes", "off", "no"):
            return await message.reply_text("Usage: /reporting on|off")
        enabled = value in ("on", "yes")

    if message.chat.type == ChatType.PRIVATE:
        if enabled is None:
            doc = await report_user_settings.find_one(
                {"user_id": message.from_user.id}
            ) or {}
            current = doc.get("should_report", True)
            return await message.reply_text(
                f"Your private report notifications are {'ON' if current else 'OFF'}. "
                "Use /reporting on|off to change this."
            )
        await report_user_settings.update_one(
            {"user_id": message.from_user.id},
            {"$set": {"should_report": enabled}},
            upsert=True,
        )
        return await message.reply_text(
            "Private report notifications enabled."
            if enabled else "Private report notifications disabled."
        )

    if not await _is_group_admin(message.chat.id, message.from_user.id):
        return await message.reply_text("Only group admins can change group reporting.")
    if enabled is None:
        doc = await report_chat_settings.find_one(
            {"chat_id": message.chat.id}
        ) or {}
        current = doc.get("should_report", True)
        return await message.reply_text(
            f"Group reporting is {'ON' if current else 'OFF'}. "
            "Use /reporting on|off to change this."
        )
    await report_chat_settings.update_one(
        {"chat_id": message.chat.id},
        {"$set": {"should_report": enabled}},
        upsert=True,
    )
    await message.reply_text(
        "Group reports enabled for opted-in admins."
        if enabled else "Group reports disabled."
    )


async def admin_wants_reports(user_id: int) -> bool:
    doc = await report_user_settings.find_one({"user_id": user_id}) or {}
    return bool(doc.get("should_report", True))


async def group_reports_enabled(chat_id: int) -> bool:
    doc = await report_chat_settings.find_one({"chat_id": chat_id}) or {}
    return bool(doc.get("should_report", True))


__all__ = ["reporting_settings", "admin_wants_reports", "group_reports_enabled"]
