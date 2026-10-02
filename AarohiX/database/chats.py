from AarohiX import db

chatsdb = db.chatsdb


async def get_served_chats() -> list:
    chats = chatsdb.find({"chat_id": {"$lt": 0}})
    if not chats:
        return []
    chats_list = []
    for chat in await chats.to_list(length=1000000000):
        chats_list.append(chat)
    return chats_list


async def is_served_chat(chat_id: int) -> bool:
    chat = await chatsdb.find_one({"chat_id": chat_id})
    if not chat:
        return False
    return True


async def add_served_chat(chat_id: int):
    is_served = await is_served_chat(chat_id)
    if is_served:
        return
    return await chatsdb.insert_one({"chat_id": chat_id})


async def remove_served_chat(chat_id: int):
    is_served = await is_served_chat(chat_id)
    if not is_served:
        return
    return await chatsdb.delete_one({"chat_id": chat_id})
EOF
cat > AarohiX/ai.py <<'EOF'
"""Thin client for the Elite LLMs OpenAI-compatible API."""
import base64
import io

import httpx

from config import AI_MODEL, ELITE_API_KEY, ELITE_BASE_URL

PERSONA = (
    "You are Aarohi, a sweet, witty and friendly chatbot on Telegram. "
    "Reply in Hinglish (Hindi written in Roman script) unless the user writes in "
    "another language. Keep replies short and natural (1-4 sentences) with a few "
    "emojis. In group chats messages look like 'Name: text'; answer that person "
    "directly without repeating the name label."
)

_http = httpx.AsyncClient(timeout=90)


def _auth() -> dict:
    return {"Authorization": f"Bearer {ELITE_API_KEY}"}


def _ids(payload) -> list:
    items = payload.get("data", []) if isinstance(payload, dict) else payload
    return [m["id"] if isinstance(m, dict) else m for m in items or []]


async def chat_models() -> list:
    r = await _http.get(f"{ELITE_BASE_URL}/models")
    r.raise_for_status()
    return _ids(r.json())


async def image_models() -> list:
    r = await _http.get(f"{ELITE_BASE_URL}/images/models")
    r.raise_for_status()
    return _ids(r.json())


async def ask_ai(messages: list, model: str = None) -> str:
    r = await _http.post(
        f"{ELITE_BASE_URL}/chat/completions",
        headers=_auth(),
        json={
            "model": model or AI_MODEL,
            "messages": [{"role": "system", "content": PERSONA}] + messages,
        },
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


async def make_image(prompt: str, model: str):
    """Returns a URL string or an in-memory file, whichever the API gives."""
    r = await _http.post(
        f"{ELITE_BASE_URL}/images/generations",
        headers=_auth(),
        json={"model": model, "prompt": prompt, "n": 1},
    )
    r.raise_for_status()
    d = r.json()["data"][0]
    if d.get("url"):
        return d["url"]
    buf = io.BytesIO(base64.b64decode(d["b64_json"]))
    buf.name = "aarohi.png"
    return buf
EOF
cat > AarohiX/modules/chatbot.py <<'EOF'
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
from AarohiX.ai import ask_ai, chat_models, image_models, make_image

# One document per chat: {_id, enabled, model, msgs}
store = db.ai_chats
MAX_MESSAGES = 12  # remembered messages per chat
BUSY = "Abhi thoda busy hu, thodi der baad try karo 🥺"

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


# ---------- group on/off ----------
@AarohiX.on_message(filters.command("chatbot") & filters.group)
async def chatbot_menu(client: Client, m: Message):
    if not m.from_user or not await is_admin(client, m.chat.id, m.from_user.id):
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
async def reset_memory(_, m: Message):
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
    if m.chat.type != ChatType.PRIVATE and not await is_admin(
        client, m.chat.id, m.from_user.id
    ):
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
    style = args[0] if args and args[0] in styles else "image-photorealistic"
    prompt = " ".join(args[1:] if args and args[0] in styles else args)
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
    await m.reply_photo(photo, caption=f"{style}: {prompt}"[:1000], parse_mode=ParseMode.DISABLED)


# ---------- the AI chat itself ----------
def is_addressed(client: Client, m: Message) -> bool:
    """Private: always. Groups: reply to the bot, @mention, or message starting with 'aarohi'."""
    if m.chat.type == ChatType.PRIVATE:
        return True
    r = m.reply_to_message
    if r and r.from_user and r.from_user.id == client.id:
        return True
    text = m.text.lower()
    return f"@{client.username}".lower() in text or text.startswith("aarohi")


@AarohiX.on_message(filters.text & ~filters.bot & ~filters.via_bot, group=4)
async def chatbot_ai(client: Client, m: Message):
    text = m.text.strip()
    if not text or text[0] in "/!?#.":
        return  # commands are handled above
    if not m.from_user or not is_addressed(client, m):
        return
    doc = await get_doc(m.chat.id)
    if m.chat.type != ChatType.PRIVATE and not doc.get("enabled", True):
        return

    text = text.replace(f"@{client.username}", "").strip() or "hi"
    if m.chat.type != ChatType.PRIVATE:
        text = f"{m.from_user.first_name}: {text}"
    msgs = (doc.get("msgs", []) + [{"role": "user", "content": text}])[-MAX_MESSAGES:]

    await client.send_chat_action(m.chat.id, ChatAction.TYPING)
    try:
        reply = await ask_ai(msgs, doc.get("model"))
    except Exception as e:
        LOGGER.error(f"AI request failed: {e}")
        return await m.reply_text(BUSY)
    if not reply:
        return

    msgs = (msgs + [{"role": "assistant", "content": reply}])[-MAX_MESSAGES:]
    await set_doc(m.chat.id, msgs=msgs)
    for i in range(0, len(reply), 4000):
        await m.reply_text(reply[i : i + 4000], parse_mode=ParseMode.DISABLED)
EOF
grep -q ELITE_API_KEY config.py || cat >> config.py <<'EOT'

ELITE_API_KEY = getenv("ELITE_API_KEY", "theelitekey")
ELITE_BASE_URL = getenv("ELITE_BASE_URL", "https://elite-llms.vercel.app/v1")
AI_MODEL = getenv("AI_MODEL", "gpt-5.6-luna")
EOT
pip3 install -q httpx || pip3 install -q --break-system-packages httpx
echo "--- CHECK ---"; head -1 AarohiX/database/chats.py; ls AarohiX/ai.py; grep -c ELITE_API_KEY config.py
