"""AarohiX/ai.py - AI helper for chatbot.py (OpenAI-compatible API)."""
import io
import base64

import httpx

from config import AI_MODEL, ELITE_API_KEY, AI_BASE_URL

SYSTEM_PROMPT = (
    "You are dil ai, a friendly, playful girl chatting on Telegram. "
    "Reply in the same language the user writes in (Hinglish is fine). "
    "Keep replies short and natural, use emojis sparingly."
)

DEFAULT_IMAGE_STYLES = ["image-photorealistic", "image-anime", "image-art"]
TIMEOUT = httpx.Timeout(60.0, connect=10.0)


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {ELITE_API_KEY}",
        "Content-Type": "application/json",
    }


async def _all_models() -> list[str]:
    async with httpx.AsyncClient(timeout=TIMEOUT) as http:
        r = await http.get(f"{AI_BASE_URL}/models", headers=_headers())
        r.raise_for_status()
        return [m["id"] for m in r.json().get("data", [])]


async def chat_models() -> list[str]:
    """Models usable for chat (image models excluded)."""
    names = [n for n in await _all_models() if not n.startswith("image-")]
    return names or [AI_MODEL]


async def image_models() -> list[str]:
    """Image styles, e.g. image-photorealistic."""
    try:
        names = [n for n in await _all_models() if n.startswith("image-")]
    except Exception:
        names = []
    return names or DEFAULT_IMAGE_STYLES


async def ask_ai(msgs: list[dict], model: str | None = None) -> str:
    """msgs: [{'role': 'user'|'assistant', 'content': str}, ...]"""
    payload = {
        "model": model or AI_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}] + msgs,
        "temperature": 0.8,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as http:
        r = await http.post(
            f"{AI_BASE_URL}/chat/completions", headers=_headers(), json=payload
        )
        r.raise_for_status()
        data = r.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


async def make_image(prompt: str, style: str = "image-photorealistic") -> io.BytesIO:
    """Returns a BytesIO that pyrogram's reply_photo can send."""
    payload = {"model": style, "prompt": prompt, "n": 1, "size": "1024x1024"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as http:
        r = await http.post(
            f"{AI_BASE_URL}/images/generations", headers=_headers(), json=payload
        )
        r.raise_for_status()
        item = r.json()["data"][0]
        if item.get("b64_json"):
            raw = base64.b64decode(item["b64_json"])
        else:
            img = await http.get(item["url"])
            img.raise_for_status()
            raw = img.content
    bio = io.BytesIO(raw)
    bio.name = "image.png"
    return bio
