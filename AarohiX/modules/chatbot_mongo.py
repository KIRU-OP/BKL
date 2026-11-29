import re
import shutil
import os

from pyrogram import Client, filters
from pyrogram.enums import ChatAction, ChatMemberStatus, ChatType, ParseMode
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from config import AI_MODEL
from AarohiX import LOGGER, OWNER, AarohiX, db
from AarohiX.ai import ask_ai, chat_models, image_models, make_image, make_voice

# One document per chat: {_id, enabled, model, msgs}
store = db.ai_chats
MAX_MESSAGES = 12  # remembered messages per chat
BUSY = "Abhi thoda busy hu, thodi der baad try karo 🥺"
DEFAULT_STYLE = "image-photorealistic"
VOICE_RE = re.compile(
    r"\bvoice\b|\bvn\b|\baudio\b|\ba+w?a+a?z\b|\bawaaz\b|\bawaz\b|\bavaz\b|आवाज|bol\s*ke|bolke",
    re.I,
)

# Natural group-chat triggers: greetings and short casual prompts without a mention.
AUTO_COOLDOWN = 20
AUTO_MAX_LEN = 200
_last_auto = {}
AUTO_RE = re.compile(
    r"\\b(h+i+|h+e+l+o+|hlo+|hy+|he+y+|namaste|namaskar|salam)\\b"
    r"|good\\s*(morning|night|evening|afternoon)|\\bgm\\b|\\bgn\\b"
    r"|k(ai|e)se\\s*ho|k(ai|e)sa\\s*h(ai|e)|k(ai|e)si\\s*ho"
    r"|kya\\s*(kar|kr)\\s*(rah|rh)[aeiy]+|kya\\s*haal|kya\\s*chal"
    r"|group.{0,25}(dead|date|shant|sunsan|boring|sunna)"
    r"|koi\\s*(hai|h)\\b|sab\\s*kaha|kaha\\s*ho"
    r"|नमस्ते|हेलो|हाय|कैसे\\s*हो|कैसी\\s*हो|क्या\\s*कर",
    re.I,
)


TOGGLE_BTN = InlineKeyboardMarkup(
    [[
        InlineKeyboardButton("Enable", callback_data="ai_on"),
        InlineKeyboardButton("Disable", callback_data="ai_off"),
    ]]
)


async def get_doc(chat_id: int) -> dict:
    return await store.find_one({"_id": chat_id}) or {}


async def set_doc(chat_id: int, **fields):
    await store.update_one({"_id": chat_id}, {"$set": fields}, upsert=True)


async def is_admin(client: Client, chat_id: int, user_id: int) -> bool:
    if user_id == OWNER:
        return True
    try:
        member = await client.get_chat_member(chat_id, user_id)
    except Exception:
        return False
    return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)


async def can_manage(client: Client, m: Message) -> bool:
    """Private chats: always. Groups: admins only."""
    if m.chat.type == ChatType.PRIVATE:
        return True
    return bool(m.from_user) and await is_admin(client, m.chat.id, m.from_user.id)


# ---------- group on/off ----------
@AarohiX.on_message(filters.command("chatbot") & filters.group)
async def chatbot_menu(client: Client, m: Message):
    if not await can_manage(client, m):
        return await m.reply_text("Sirf admins ye command use kar sakte hain.")
    on = (await get_doc(m.chat.id)).get("enabled", True)
    await m.reply_text(
        f"Chatbot in **{m.chat.title}** is **{'ON' if on else 'OFF'}**.",
        reply_markup=TOGGLE_BTN,
    )


@AarohiX.on_callback_query(filters.regex("^ai_(on|off)$"), group=-1)
async def chatbot_toggle(client: Client, q: CallbackQuery):
    if not await is_admin(client, q.message.chat.id, q.from_user.id):
        return await q.answer("Sirf admins ye badal sakte hain.", show_alert=True)
    on = q.data == "ai_on"
    await set_doc(q.message.chat.id, enabled=on)
    await q.edit_message_text(
        f"Chatbot **{'enabled' if on else 'disabled'}** by {q.from_user.mention}."
    )


# ---------- memory / model / image ----------
@AarohiX.on_message(filters.command("reset"))
async def reset_memory(client: Client, m: Message):
    if not await can_manage(client, m):
        return await m.reply_text("Sirf admins memory clear kar sakte hain.")
    await store.update_one({"_id": m.chat.id}, {"$unset": {"msgs": ""}})
    await m.reply_text("Memory clear ho gayi 🧹")


@AarohiX.on_message(filters.command("models"))
async def models_cmd(_, m: Message):
    try:
        names = await chat_models()
    except Exception as e:
        LOGGER.error(f"models failed: {e}")
        return await m.reply_text(BUSY)
    await m.reply_text(
        "Available models:\n" + "\n".join(f"`{n}`" for n in names)
        + "\n\nUse: /model <name>"
    )


@AarohiX.on_message(filters.command("model"))
async def model_cmd(client: Client, m: Message):
    doc = await get_doc(m.chat.id)
    if len(m.command) < 2:
        return await m.reply_text(f"Current model: `{doc.get('model') or AI_MODEL}`")
    if not await can_manage(client, m):
        return await m.reply_text("Sirf admins model badal sakte hain.")
    name = m.command[1]
    try:
        if name not in await chat_models():
            return await m.reply_text("Ye model nahi mila. /models dekho.")
    except Exception as e:
        LOGGER.error(f"model check failed: {e}")
        return await m.reply_text(BUSY)
    await set_doc(m.chat.id, model=name)
    await m.reply_text(f"Model set: `{name}`")


@AarohiX.on_message(filters.command("image"))
async def image_cmd(client: Client, m: Message):
    args = m.command[1:]
    try:
        styles = await image_models()
    except Exception as e:
        LOGGER.error(f"image models failed: {e}")
        return await m.reply_text(BUSY)
    if not styles:
        return await m.reply_text(BUSY)

    if args and args[0] in styles:
        style, prompt = args[0], " ".join(args[1:])
    else:
        style = DEFAULT_STYLE if DEFAULT_STYLE in styles else styles[0]
        prompt = " ".join(args)

    if not prompt:
        return await m.reply_text(
            "Use: /image [style] <prompt>\nStyles: " + ", ".join(f"`{s}`" for s in styles)
        )
    await client.send_chat_action(m.chat.id, ChatAction.UPLOAD_PHOTO)
    try:
        photo = await make_image(prompt, style)
    except Exception as e:
        LOGGER.error(f"image failed: {e}")
        return await m.reply_text("Image nahi ban payi, dobara try karo.")
    await m.reply_photo(
        photo, caption=f"{style}: {prompt}"[:1000], parse_mode=ParseMode.DISABLED
    )


# ---------- the AI chat itself ----------
def is_addressed(client: Client, m: Message) -> bool:
    """Private: always. Groups: reply to the bot, @mention, or message starting with 'aarohi'."""
    if m.chat.type == ChatType.PRIVATE:
        return True
    r = m.reply_to_message
    if r and r.from_user and r.from_user.id == client.me.id:
        return True
    text = (m.text or "").lower()
    return f"@{client.me.username}".lower() in text or text.startswith("aarohi")


def is_auto_trigger(client: Client, m: Message, text: str) -> bool:
    if m.chat.type == ChatType.PRIVATE or len(text) > AUTO_MAX_LEN:
        return False
    r = m.reply_to_message
    if r and (not r.from_user or r.from_user.id != client.me.id):
        return False
    import time
    if time.time() - _last_auto.get(m.chat.id, 0) < AUTO_COOLDOWN:
        return False
    return bool(AUTO_RE.search(text))


@AarohiX.on_message(filters.text & ~filters.bot & ~filters.via_bot, group=4)
async def chatbot_ai(client: Client, m: Message):
    text = m.text.strip()
    if not text or text[0] in "/!?#.":
        return  # commands are handled above
    if not m.from_user:
        return
    addressed = is_addressed(client, m)
    auto = False
    if not addressed:
        auto = is_auto_trigger(client, m, text)
        if not auto:
            return
    doc = await get_doc(m.chat.id)
    if m.chat.type != ChatType.PRIVATE and not doc.get("enabled", True):
        return

    text = text.replace(f"@{client.me.username}", "").strip() or "hi"
    want_voice = bool(VOICE_RE.search(text))
    if m.chat.type != ChatType.PRIVATE:
        text = f"{m.from_user.first_name}: {text}"
    msgs = (doc.get("msgs", []) + [{"role": "user", "content": text}])[-MAX_MESSAGES:]

    await client.send_chat_action(
        m.chat.id, ChatAction.RECORD_AUDIO if want_voice else ChatAction.TYPING
    )
    try:
        reply = await ask_ai(msgs, doc.get("model"), voice=want_voice)
    except Exception as e:
        LOGGER.error(f"AI request failed: {e}")
        return await m.reply_text(BUSY)
    if not reply:
        return

    msgs = (msgs + [{"role": "assistant", "content": reply}])[-MAX_MESSAGES:]
    await set_doc(m.chat.id, msgs=msgs)
    if auto:
        import time
        _last_auto[m.chat.id] = time.time()

    if want_voice:
        path = None
        try:
            path = await make_voice(reply)
            await client.send_chat_action(m.chat.id, ChatAction.UPLOAD_AUDIO)
            return await m.reply_voice(path)
        except Exception as e:
            LOGGER.error(f"voice failed: {e}")  # fall back to text below
        finally:
            if path:
                shutil.rmtree(os.path.dirname(path), ignore_errors=True)

    for i in range(0, len(reply), 4000):
        await m.reply_text(reply[i : i + 4000], parse_mode=ParseMode.DISABLED)
