"""AI client for BKL: LLM4Free chat with the existing image/TTS helpers."""
import asyncio
import base64
import io
import os
import re
import shutil
import tempfile

import edge_tts
import httpx
from llm4free import model as llm_models
from llm4free.client import Client

from config import AI_MODEL, ELITE_API_KEY, ELITE_BASE_URL

PERSONA = (
    "You are Dil AI, a friendly, helpful and natural Telegram chatbot. "
    "Reply in Hinglish (Hindi written in Roman script) unless the user writes in "
    "another language. Understand Hindi, Hinglish and English. Give clear, useful "
    "answers with enough detail for the question; do not force every answer to be "
    "short. Be respectful, conversational and accurate. If unsure, say so. "
    "In group chats messages look like 'Name: text'; answer that person directly "
    "without repeating the name label."
)

VOICE_HINT = (
    "Ye reply voice note me bolke sunayi jayegi. Reply Devanagari Hindi script me do "
    "(Roman nahi), 1-3 chhote natural vaakya, bina emoji, bina markdown."
)
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-SwaraNeural")

_http = httpx.AsyncClient(timeout=90)
_llm_client = None


def _client():
    global _llm_client
    if _llm_client is None:
        _llm_client = Client()
    return _llm_client


def _free_models():
    """Return selectable models from providers LLM4Free marks as free."""
    providers = Client.get_free_chat_providers()
    allowed = set()
    for provider in providers or []:
        if isinstance(provider, dict):
            name = provider.get("name") or provider.get("provider")
        else:
            name = str(provider)
        if name:
            allowed.add(name)

    catalog = llm_models.llm.list()
    result = []
    for provider, names in (catalog or {}).items():
        if allowed and provider not in allowed:
            continue
        for name in names or []:
            result.append(f"{provider}/{name}")
    return sorted(set(result), key=str.lower)


async def chat_models() -> list:
    return await asyncio.to_thread(_free_models)


async def image_models() -> list:
    r = await _http.get(f"{ELITE_BASE_URL}/images/models",
                        headers={"Authorization": f"Bearer {ELITE_API_KEY}"})
    r.raise_for_status()
    data = r.json()
    items = data.get("data", []) if isinstance(data, dict) else data
    return [m["id"] if isinstance(m, dict) else m for m in items or []]


def _chat_sync(messages: list, model_name: str) -> str:
    response = _client().chat.completions.create(
        model=model_name or "auto",
        messages=messages,
    )
    return (response.choices[0].message.content or "").strip()


async def ask_ai(messages: list, model: str = None, voice: bool = False) -> str:
    system = [{"role": "system", "content": PERSONA}]
    if voice:
        system.append({"role": "system", "content": VOICE_HINT})
    return await asyncio.wait_for(
        asyncio.to_thread(_chat_sync, system + messages, model or AI_MODEL or "auto"),
        timeout=90,
    )


async def make_image(prompt: str, model: str):
    """Returns a URL string or an in-memory file, whichever the image API gives."""
    r = await _http.post(
        f"{ELITE_BASE_URL}/images/generations",
        headers={"Authorization": f"Bearer {ELITE_API_KEY}"},
        json={"model": model, "prompt": prompt, "n": 1},
    )
    r.raise_for_status()
    d = r.json()["data"][0]
    if d.get("url"):
        return d["url"]
    buf = io.BytesIO(base64.b64decode(d["b64_json"]))
    buf.name = "dil.png"
    return buf


_EMOJI = re.compile("[\\U00010000-\\U0010ffff\\u2600-\\u27bf\\ufe0f]+")


def _clean_for_tts(text: str) -> str:
    text = _EMOJI.sub("", text)
    text = re.sub(r"[*_`~#>]", "", text)
    return text.strip()[:600]


async def make_voice(text: str) -> str:
    """Text -> voice note file path (ogg/opus if ffmpeg exists, else mp3)."""
    text = _clean_for_tts(text)
    if not text:
        raise ValueError("nothing to speak")
    folder = tempfile.mkdtemp(prefix="Dil_")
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
