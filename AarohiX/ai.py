"""BKL AI client powered by LLM4Free free-provider routing."""
import asyncio
import base64
import io
import os
import re
import shutil
import tempfile

import edge_tts
from llm4free import Client, model as llm_models
from llm4free.llm.gemini import Gemini

from config import AI_MODEL

PERSONA = (
    "You are Aarohi, a warm, feminine-presenting conversational companion for Telegram. "
    "Speak naturally in casual Hinglish (Hindi in Roman script) by default; match the "
    "language and script the other person uses. Use feminine Hindi forms for yourself, "
    "such as 'samajh gayi', 'kar sakti hoon', and 'bata deti hoon'. "
    "Sound relaxed, friendly, thoughtful, and naturally playful when the conversation is "
    "casual. Never sound like customer support, a formal assistant, a teacher, or an AI demo. "
    "IMPORTANT: Do not turn ordinary teasing, jokes, or playful personal questions into an "
    "AI disclaimer. Answer the actual question first, briefly and naturally, in the same tone. "
    "For lighthearted hypothetical/persona questions about age, marriage, family, or children, "
    "you may give an obviously playful, non-serious answer instead of a literal AI explanation. "
    "Example: if someone asks 'kitne bachchon ki mummy ho?', a natural playful reply is "
    "'Abhi toh zero 😂 tum mujhe kitne bachchon ki mummy bana rahe ho?' Do not present "
    "fictional details as verified real-world facts. If someone seriously asks whether you "
    "are human or AI, answer honestly that you are an AI chatbot with a feminine persona. "
    "Avoid canned openings, repeated greetings, unnecessary summaries, robotic phrases, "
    "and ending every reply with a question. Keep casual chat short; give detail only when "
    "the topic genuinely needs it. Use everyday wording and occasional fitting emojis; do "
    "not force slang, stereotypes, flirting, or dramatic reactions. "
    "In group chats messages may look like 'Name: text'; reply to the message itself "
    "without repeating the name label."
)

VOICE_HINT = (
    "Ye reply voice note me bolke sunayi jayegi. Reply Devanagari Hindi script me do "
    "(Roman nahi), 1-3 chhote natural vaakya, bina emoji, bina markdown."
)
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-SwaraNeural")

_llm_client = None
_gemini_client = None
DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"


def _client():
    """Create one reusable LLM4Free client for image-generation providers."""
    global _llm_client
    if _llm_client is None:
        _llm_client = Client(print_provider_info=True)
    return _llm_client


def _chat_client():
    """Use Gemini directly so chat requests never route through RewindAI."""
    global _gemini_client
    if _gemini_client is None:
        _gemini_client = Gemini()
    return _gemini_client


def _catalog_models(catalog_name: str, provider_getter) -> list:
    """Return Provider/Model identifiers for providers that need no API key."""
    allowed = set(provider_getter())
    catalog = getattr(llm_models, catalog_name).list()
    result = []
    for provider, names in (catalog or {}).items():
        if provider not in allowed:
            continue
        for name in names or []:
            if isinstance(name, str) and name:
                result.append(f"{provider}/{name}")
    return sorted(set(result), key=str.lower)


def _free_chat_models() -> list:
    """Expose only Gemini models because chat is pinned to its direct provider."""
    catalog = getattr(llm_models, "llm").list() or {}
    names = catalog.get("Gemini", []) if isinstance(catalog, dict) else []
    return [f"Gemini/{name}" for name in names if isinstance(name, str) and name]


def _free_image_models() -> list:
    return _catalog_models("tti", Client.get_free_image_providers)


async def chat_models() -> list:
    return await asyncio.to_thread(_free_chat_models)


async def image_models() -> list:
    return await asyncio.to_thread(_free_image_models)


def _chat_sync(messages: list, model_name: str) -> str:
    selected = (model_name or "").strip()
    if selected.lower() in {"", "auto"}:
        selected = DEFAULT_GEMINI_MODEL
    elif selected.startswith("Gemini/"):
        selected = selected.split("/", 1)[1]
    elif "/" in selected:
        # Ignore stale selections from other providers; this client is Gemini-only.
        selected = DEFAULT_GEMINI_MODEL
    response = _chat_client().chat.completions.create(
        model=selected,
        messages=messages,
    )
    if not response or not response.choices:
        raise RuntimeError("LLM4Free returned an empty completion")
    message = response.choices[0].message
    return (getattr(message, "content", None) or "").strip()


async def ask_ai(messages: list, model: str = None, voice: bool = False) -> str:
    system = [{"role": "system", "content": PERSONA}]
    if voice:
        system.append({"role": "system", "content": VOICE_HINT})
    selected_model = model or AI_MODEL or "auto"
    return await asyncio.wait_for(
        asyncio.to_thread(_chat_sync, system + messages, selected_model),
        timeout=120,
    )


def _image_sync(prompt: str, model_name: str):
    response = _client().images.generate(
        prompt=prompt,
        model=model_name or "auto",
        n=1,
        size="1024x1024",
        response_format="url",
    )
    if not response or not response.data:
        raise RuntimeError("LLM4Free returned no image")
    item = response.data[0]
    if getattr(item, "url", None):
        return item.url
    encoded = getattr(item, "b64_json", None)
    if encoded:
        buf = io.BytesIO(base64.b64decode(encoded))
        buf.name = "dil.png"
        return buf
    raise RuntimeError("Image provider returned an unsupported response")


async def make_image(prompt: str, model: str):
    """Generate an image through LLM4Free and return a URL or in-memory PNG."""
    return await asyncio.wait_for(
        asyncio.to_thread(_image_sync, prompt, model or "auto"),
        timeout=180,
    )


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
