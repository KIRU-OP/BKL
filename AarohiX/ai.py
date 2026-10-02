"""Thin client for the Elite LLMs OpenAI-compatible API."""
import asyncio
import base64
import io
import os
import re
import shutil
import tempfile

import edge_tts
import httpx

from config import AI_MODEL, ELITE_API_KEY, ELITE_BASE_URL

PERSONA = (
    "You are Aarohi, a sweet, witty and friendly chatbot on Telegram. "
    "Reply in Hinglish (Hindi written in Roman script) unless the user writes in "
    "another language. Keep replies short and natural (1-4 sentences) with a few "
    "emojis. In group chats messages look like 'Name: text'; answer that person "
    "directly without repeating the name label."
)

VOICE_HINT = (
    "Ye reply voice note me bolke sunayi jayegi. Reply Devanagari Hindi script me do "
    "(Roman nahi), 1-3 chhote natural vaakya, ek pyari ladki ki tarah, "
    "bina emoji, bina markdown."
)
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-SwaraNeural")  # female Hindi voice

_http = httpx.AsyncClient(timeout=90)


def _auth() -> dict:
    return {"Authorization": f"Bearer {ELITE_API_KEY}"}


def _ids(payload) -> list:
    items = payload.get("data", []) if isinstance(payload, dict) else payload
    return [m["id"] if isinstance(m, dict) else m for m in items or []]


async def chat_models() -> list:
    r = await _http.get(f"{ELITE_BASE_URL}/models", headers=_auth())
    r.raise_for_status()
    return _ids(r.json())


async def image_models() -> list:
    r = await _http.get(f"{ELITE_BASE_URL}/images/models", headers=_auth())
    r.raise_for_status()
    return _ids(r.json())


async def ask_ai(messages: list, model: str = None, voice: bool = False) -> str:
    system = [{"role": "system", "content": PERSONA}]
    if voice:
        system.append({"role": "system", "content": VOICE_HINT})
    r = await _http.post(
        f"{ELITE_BASE_URL}/chat/completions",
        headers=_auth(),
        json={
            "model": model or AI_MODEL,
            "messages": system + messages,
        },
    )
    r.raise_for_status()
    content = r.json()["choices"][0]["message"].get("content") or ""
    return content.strip()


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


_EMOJI = re.compile("[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]+")


def _clean_for_tts(text: str) -> str:
    text = _EMOJI.sub("", text)
    text = re.sub(r"[*_`~#>]", "", text)
    return text.strip()[:600]


async def make_voice(text: str) -> str:
    """Text -> voice note file path (ogg/opus if ffmpeg exists, else mp3).
    Caller must delete the folder: shutil.rmtree(os.path.dirname(path), ignore_errors=True)
    """
    text = _clean_for_tts(text)
    if not text:
        raise ValueError("nothing to speak")
    folder = tempfile.mkdtemp(prefix="aarohi_")
    mp3 = os.path.join(folder, "voice.mp3")
    await edge_tts.Communicate(text, TTS_VOICE).save(mp3)
    if shutil.which("ffmpeg"):
        ogg = os.path.join(folder, "voice.ogg")
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", mp3, "-c:a", "libopus", "-b:a", "32k", ogg,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        if proc.returncode == 0 and os.path.exists(ogg):
            return ogg
    return mp3
