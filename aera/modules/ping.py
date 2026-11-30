

import asyncio
import random
import time

import httpx

from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.types import InlineKeyboardMarkup, Message

from config import OWNER_ID, OWNER_USERNAME
from aera import aera
from aera.database.chats import add_served_chat
from aera.database.users import add_served_user
from aera.modules.helpers import PNG_BTN


#----------------IMG-------------#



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


#----------------IMG-------------#

#---------------STICKERS---------------#

# Random Stickers
STICKER = [
    "CAACAgUAAx0CYlaJawABBy4vZaieO6T-Ayg3mD-JP-f0yxJngIkAAv0JAALVS_FWQY7kbQSaI-geBA",
    "CAACAgUAAx0CYlaJawABBy4rZaid77Tf70SV_CfjmbMgdJyVD8sAApwLAALGXCFXmCx8ZC5nlfQeBA",
    "CAACAgUAAx0CYlaJawABBy4jZaidvIXNPYnpAjNnKgzaHmh3cvoAAiwIAAIda2lVNdNI2QABHuVVHgQ",
]

#---------------STICKERS---------------#



PING_TARGETS = {
    "Telegram Bot API": "https://api.telegram.org",
    "GitHub API": "https://api.github.com",
    "Jikan API": "https://api.jikan.moe/v4",
}


async def _probe_target(client, name, url):
    started = time.perf_counter()
    try:
        response = await client.get(url)
        elapsed = (time.perf_counter() - started) * 1000
        return name, response.status_code, elapsed
    except httpx.HTTPError:
        return name, None, (time.perf_counter() - started) * 1000


@aera.on_cmd("pingall")
async def ping_all(_, message: Message):
    if not message.from_user or not OWNER_ID or message.from_user.id != OWNER_ID:
        return await message.reply_text("This diagnostic is available only to the configured bot owner.")
    status = await message.reply_text("Checking configured public service endpoints…")
    timeout = httpx.Timeout(5.0, connect=3.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        results = await asyncio.gather(*(
            _probe_target(client, name, url)
            for name, url in PING_TARGETS.items()
        ))
    lines = ["<b>External service checks</b>"]
    for name, code, elapsed in results:
        state = f"HTTP {code}" if code is not None else "Unavailable"
        lines.append(f"• {name}: {state} — {elapsed:.1f} ms")
    await status.edit_text("\\n".join(lines), parse_mode="html")


@aera.on_cmd("ping")
async def ping(_, message: Message):
    await message.reply_sticker(sticker=random.choice(STICKER))
    start = time.perf_counter()
    loda = await message.reply_photo(
        photo=random.choice(IMG),
        caption="ᴘɪɴɢɪɴɢ...",
    )
    try:
        await message.delete()
    except:
        pass

    ms = (time.perf_counter() - start) * 1000
    await loda.edit_caption(
        text=f"нey вαву!!\n{aera.name} ιѕ alιve 🥀 αnd worĸιng ғιne wιтн a pιng oғ\n➥ `{ms}` ms\n\n<b>|| мαdє ωιтн ❣️ ву [𝐕 𝚬 𝚴 𝚶 𝚳 ⴕ](https://t.me/{OWNER_USERNAME}) ||</b>",
        reply_markup=InlineKeyboardMarkup(PNG_BTN),
    )
    if message.chat.type == ChatType.PRIVATE:
        await add_served_user(message.from_user.id)
    else:
        await add_served_chat(message.chat.id)
