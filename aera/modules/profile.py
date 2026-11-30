"""MongoDB-backed personal profile commands adapted from GojoRobot.

Upstream reference: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0. Profile fields are self-managed; users cannot overwrite
another person's bio/about text.
"""
import html

from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.errors import RPCError

from aera import aera
from aera.database.aera import user_profiles


MAX_PROFILE_LENGTH = 500


async def _target_user(message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if len(message.command) > 1:
        try:
            return await aera.get_users(message.command[1])
        except RPCError:
            return None
    return message.from_user


async def _show_profile(message, field, label):
    user = await _target_user(message)
    if not user:
        return await message.reply_text("User not found. Reply to a message or provide a username/ID.")
    profile = await user_profiles.find_one({"_id": user.id}) or {}
    value = (profile.get(field) or "").strip()
    name = html.escape(user.first_name or "User")
    if user.last_name:
        name += " " + html.escape(user.last_name)
    if not value:
        return await message.reply_text(
            f"{name} has not set their {label} yet.",
            parse_mode=ParseMode.HTML,
        )
    return await message.reply_text(
        f"<b>{name} — {label}</b>\n{html.escape(value)}",
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


@aera.on_message(filters.command("setme") & filters.private | (filters.command("setme") & filters.group))
async def set_about(_, message):
    if not message.from_user:
        return
    value = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not value:
        return await message.reply_text("Usage: /setme your about text")
    if len(value) > MAX_PROFILE_LENGTH:
        return await message.reply_text(f"About text must be {MAX_PROFILE_LENGTH} characters or fewer.")
    await user_profiles.update_one(
        {"_id": message.from_user.id},
        {"$set": {"user_id": message.from_user.id, "about": value}},
        upsert=True,
    )
    await message.reply_text("Your about text has been saved.")


@aera.on_message(filters.command("me"))
async def get_about(_, message):
    await _show_profile(message, "about", "about")


@aera.on_message(filters.command("setbio"))
async def set_bio(_, message):
    if not message.from_user:
        return
    value = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not value:
        return await message.reply_text("Usage: /setbio your bio")
    if len(value) > MAX_PROFILE_LENGTH:
        return await message.reply_text(f"Bio must be {MAX_PROFILE_LENGTH} characters or fewer.")
    await user_profiles.update_one(
        {"_id": message.from_user.id},
        {"$set": {"user_id": message.from_user.id, "bio": value}},
        upsert=True,
    )
    await message.reply_text("Your bio has been saved.")


@aera.on_message(filters.command("bio"))
async def get_bio(_, message):
    await _show_profile(message, "bio", "bio")


@aera.on_message(filters.command("gifid"))
async def gif_id(_, message):
    reply = message.reply_to_message
    if not reply:
        return await message.reply_text("Reply to an animation/GIF with /gifid.")
    media = reply.animation or reply.document
    if not media or (reply.document and not (reply.document.mime_type or "").startswith("video/")):
        return await message.reply_text("The replied message does not contain a GIF/animation.")
    await message.reply_text(f"<code>{html.escape(media.file_id)}</code>", parse_mode=ParseMode.HTML)


__all__ = ["set_about", "get_about", "set_bio", "get_bio", "gif_id"]
