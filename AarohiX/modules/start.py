import asyncio
import random

from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.errors import PeerIdInvalid
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from AarohiX import LOGGER, AarohiX
from AarohiX.database.chats import add_served_chat
from AarohiX.database.users import add_served_user
from AarohiX.modules.helpers import (
    CLOSE_BTN,
    DEV_OP,
    HELP_BTN,
    HELP_BUTN,
    HELP_READ,
    HELP_START,
    SOURCE_READ,
    START,
)


# ---------------- IMG ---------------- #

# Random Start Images
IMG = [
    "https://graph.org/file/210751796ff48991b86a3.jpg",
    "https://graph.org/file/7b4924be4179f70abcf33.jpg",
    "https://graph.org/file/f6d8e64246bddc26b4f66.jpg",
    "https://graph.org/file/63d3ec1ca2c965d6ef210.jpg",
    "https://graph.org/file/9f12dc2a668d40875deb5.jpg",
    "https://graph.org/file/0f89cd8d55fd9bb5130e1.jpg",
    "https://graph.org/file/e5eb7673737ada9679b47.jpg",
    "https://graph.org/file/2e4dfe1fa5185c7ff1bfd.jpg",
    "https://graph.org/file/36af423228372b8899f20.jpg",
    "https://graph.org/file/c698fa9b221772c2a4f3a.jpg",
    "https://graph.org/file/61b08f41855afd9bed0ab.jpg",
    "https://graph.org/file/744b1a83aac76cb3779eb.jpg",
    "https://graph.org/file/814cd9a25dd78480d0ce1.jpg",
    "https://graph.org/file/e8b472bcfa6680f6c6a5d.jpg",
]

# ---------------- STICKERS ---------------- #

STICKER = [
    "CAACAgUAAx0CYlaJawABBy4vZaieO6T-Ayg3mD-JP-f0yxJngIkAAv0JAALVS_FWQY7kbQSaI-geBA",
    "CAACAgUAAx0CYlaJawABBy4rZaid77Tf70SV_CfjmbMgdJyVD8sAApwLAALGXCFXmCx8ZC5nlfQeBA",
    "CAACAgUAAx0CYlaJawABBy4jZaidvIXNPYnpAjNnKgzaHmh3cvoAAiwIAAIda2lVNdNI2QABHuVVHgQ",
]

# ---------------- EMOJIS ---------------- #

EMOJIOS = ["💣", "💥", "🪄", "🧨", "⚡", "🤡", "👻", "🎃", "🎩", "🕊"]


# ---------------- PEER_ID_INVALID FIX ---------------- #
# Jis button me `user_id=` diya hota hai (jaise owner/dev ka profile button),
# Pyrogram bhejte waqt us user ko resolve karta hai. Agar bot ne us user ko
# kabhi dekha nahi to "PEER_ID_INVALID" aata hai. Isliye aise buttons ko
# url button (tg://user?id=...) me badal dete hain, jisme resolve nahi hota.
def safe_kb(rows) -> InlineKeyboardMarkup:
    fixed = []
    for row in rows:
        new_row = []
        for btn in row:
            uid = getattr(btn, "user_id", None)
            if uid:
                new_row.append(InlineKeyboardButton(btn.text, url=f"tg://user?id={uid}"))
            else:
                new_row.append(btn)
        fixed.append(new_row)
    return InlineKeyboardMarkup(fixed)


async def reply_photo_safe(m: Message, caption: str, rows=None):
    """Photo bhejta hai; PeerIdInvalid aaye to bina buttons ke dobara try karta hai."""
    markup = safe_kb(rows) if rows else None
    try:
        return await m.reply_photo(
            photo=random.choice(IMG), caption=caption, reply_markup=markup
        )
    except PeerIdInvalid:
        LOGGER.warning("PeerIdInvalid in reply_photo, retrying without buttons")
        return await m.reply_photo(photo=random.choice(IMG), caption=caption)


async def _remember(m: Message):
    """User/chat ko DB me pehle hi save kar do, taaki reply fail hone par bhi save rahe."""
    try:
        if m.chat.type == ChatType.PRIVATE:
            if m.from_user:
                await add_served_user(m.from_user.id)
        else:
            await add_served_chat(m.chat.id)
    except Exception as e:
        LOGGER.error(f"served save failed: {e}")


# ---------------- COMMANDS ---------------- #

@AarohiX.on_cmd(["start", "aistart"])
async def start(_, m: Message):
    await _remember(m)

    if m.chat.type == ChatType.PRIVATE:
        # intro animation (fail ho to bhi start chalu rahe)
        try:
            accha = await m.reply_text(text=random.choice(EMOJIOS))
            await asyncio.sleep(1.3)
            await accha.edit("Ꭻᴀʏ")
            await asyncio.sleep(0.2)
            await accha.edit("ᎫᴀʏㅤᏚʜʀᴇᴇ")
            await asyncio.sleep(0.2)
            await accha.edit("🙏|| ᎫᴀʏㅤᏚʜʀᴇᴇㅤᏒᴀᴍ ||🙏")
            await asyncio.sleep(0.2)
            await accha.delete()
            umm = await m.reply_sticker(sticker=random.choice(STICKER))
            await asyncio.sleep(2)
            await umm.delete()
        except Exception as e:
            LOGGER.warning(f"start animation skipped: {e}")

        await reply_photo_safe(
            m,
            caption=f"""**🌟 ɪɴɴᴏᴠᴀᴛɪᴠᴇ ᴀɪ ᴅᴇᴠᴇʟᴏᴘᴇʀ 🌟**

**ᴇxᴘᴇʀɪᴇɴᴄᴇ ᴛʜᴇ ғᴜᴛᴜʀᴇ ᴏғ ᴄʜᴀᴛʙᴏᴛs ᴡɪᴛʜ

[{AarohiX.name}](t.me/{AarohiX.username})!**

**ᴇɴʜᴀɴᴄɪɴɢ ᴄᴏᴍᴍᴜɴɪᴄᴀᴛɪᴏɴs, ᴏɴʟɪɴᴇ, ᴡɪᴛʜ ɪɴᴛᴇʟʟɪɢᴇɴᴄᴇ!**
**ᴡᴏʀᴋɪɴɢ ᴄᴏɴsᴛᴀɴᴛʟʏ ᴛᴏ ᴇɴʜᴀɴᴄᴇ ʏᴏᴜʀ ᴇxᴘᴇʀɪᴇɴᴄᴇ.**
━━━━━━━━━━━━━━
<b>||💬 ʜɪᴛ ʜᴇʟᴘ ʙᴜᴛᴛᴏɴ ғᴏʀ ʜᴇʟᴘ!||</b>

<b>🧑‍💻 ᴍᴀɪɴᴛᴀɪɴᴇᴅ ʙʏ : <a href='https://t.me/ll_deadly_venom_ll'>𝐕 𝚬 𝚴 𝚶 𝚳 ⴕ</a></b>""",
            rows=DEV_OP,
        )
    else:
        await reply_photo_safe(m, caption=START, rows=HELP_START)


@AarohiX.on_cmd("help")
async def help(client: AarohiX, m: Message):
    await _remember(m)

    if m.chat.type == ChatType.PRIVATE:
        await reply_photo_safe(m, caption=HELP_READ, rows=HELP_BTN)
    else:
        await reply_photo_safe(
            m,
            caption="**ʜᴇʏ, ᴘᴍ ᴍᴇ ғᴏʀ ʜᴇʟᴘ ᴄᴏᴍᴍᴀɴᴅs!**",
            rows=HELP_BUTN,
        )


@AarohiX.on_cmd("repo")
async def repo(_, m: Message):
    await m.reply_text(
        text=SOURCE_READ,
        reply_markup=safe_kb(CLOSE_BTN),
        disable_web_page_preview=True,
    )


@AarohiX.on_message(filters.new_chat_members)
async def welcome(_, m: Message):
    for member in m.new_chat_members:
        try:
            await reply_photo_safe(m, caption=START)
        except Exception as e:
            LOGGER.error(f"welcome failed: {e}")
