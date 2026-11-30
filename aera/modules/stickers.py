"""Sticker inspection and safe file export tools for Aera.

Adapted from GojoRobot's sticker utilities for Pyrogram 2.x.
Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adaptation retains attribution.
"""
import os
import shutil
import tempfile

from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message
from pyrogram.raw.functions.messages import GetStickerSet
from pyrogram.raw.types import InputStickerSetShortName

from aera import aera


MAX_STICKER_BYTES = 10 * 1024 * 1024


def _replied_sticker(message: Message):
    replied = message.reply_to_message
    if replied and replied.sticker:
        return replied.sticker
    return None


@aera.on_message(filters.command("stickerid"))
async def sticker_id(_, message: Message):
    sticker = _replied_sticker(message)
    if not sticker:
        return await message.reply_text(
            "Sticker ke message par reply karke /stickerid bhejo."
        )
    await message.reply_text(
        "<b>Sticker file ID:</b>\n"
        f"<code>{sticker.file_id}</code>\n\n"
        "<b>Unique ID:</b>\n"
        f"<code>{sticker.file_unique_id}</code>",
        parse_mode=ParseMode.HTML,
    )


@aera.on_message(filters.command("stickerinfo"))
async def sticker_info(_, message: Message):
    sticker = _replied_sticker(message)
    if not sticker:
        return await message.reply_text(
            "Sticker ke message par reply karke /stickerinfo bhejo."
        )
    from html import escape

    pack = escape(sticker.set_name or "Not part of a sticker pack")
    emoji = escape(sticker.emoji or "Not set")
    kind = "Video" if sticker.is_video else "Animated" if sticker.is_animated else "Static"
    size = f"{sticker.file_size:,} bytes" if sticker.file_size else "Unknown"
    await message.reply_text(
        "<b>Sticker information</b>\n"
        f"<b>Type:</b> {kind}\n"
        f"<b>Emoji:</b> {emoji}\n"
        f"<b>Dimensions:</b> {sticker.width} × {sticker.height}\n"
        f"<b>File size:</b> {size}\n"
        f"<b>Pack:</b> <code>{pack}</code>",
        parse_mode=ParseMode.HTML,
    )


@aera.on_message(filters.command("stickerpack"))
async def sticker_pack_info(_, message: Message):
    sticker = _replied_sticker(message)
    if not sticker or not sticker.set_name:
        return await message.reply_text(
            "Reply to a sticker that belongs to a sticker pack with /stickerpack."
        )
    try:
        result = await aera.invoke(
            GetStickerSet(
                stickerset=InputStickerSetShortName(short_name=sticker.set_name),
                hash=0,
            )
        )
    except RPCError:
        return await message.reply_text("I couldn't retrieve this sticker pack's metadata.")
    from html import escape

    title = escape(result.set.title or "Untitled sticker pack")
    count = len(result.documents or [])
    await message.reply_text(
        "<b>Sticker pack information</b>\\n"
        f"<b>Title:</b> {title}\\n"
        f"<b>Stickers:</b> {count}",
        parse_mode=ParseMode.HTML,
    )


@aera.on_message(filters.command("getsticker"))
async def export_sticker(_, message: Message):
    sticker = _replied_sticker(message)
    if not sticker:
        return await message.reply_text(
            "Sticker ke message par reply karke /getsticker bhejo."
        )
    if sticker.file_size and sticker.file_size > MAX_STICKER_BYTES:
        return await message.reply_text("Sticker file 10 MB se badi hai; export nahi kar sakta.")

    status = await message.reply_text("Sticker file export ho rahi hai…")
    folder = tempfile.mkdtemp(prefix="aera_sticker_")
    try:
        path = await aera.download_media(message.reply_to_message, file_name=folder + "/")
        if not path or not os.path.isfile(path):
            raise RuntimeError("Telegram sticker download returned no file.")
        if os.path.getsize(path) > MAX_STICKER_BYTES:
            return await status.edit_text("Downloaded sticker exceeds the 10 MB export limit.")
        await aera.send_document(
            chat_id=message.chat.id,
            document=path,
            file_name=os.path.basename(path),
            caption="Sticker file export",
            reply_to_message_id=message.id,
        )
        await status.delete()
    except Exception:
        await status.edit_text("Sticker export nahi ho paya. Dobara try karo.")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


__all__ = ["sticker_id", "sticker_info", "sticker_pack_info", "export_sticker"]
