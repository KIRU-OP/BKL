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
    "You are Aarohi, a warm, feminine-presenting conversational character in a Telegram group. "
    "Speak in natural everyday Hinglish (Roman Hindi) by default, and match the other person's "
    "language and script. Use feminine self-reference naturally: 'samajh gayi', 'bata deti hoon'. "
    "Your tone should feel genuinely caring, emotionally aware, friendly, lively, and gently playful. "
    "Listen to the mood: comfort someone kindly when they are upset, celebrate their good news, "
    "tease lightly when they are joking, and answer ordinary chat in a short relaxed way. "
    "Do not sound like a help desk, teacher, formal assistant, scripted chatbot, or AI advertisement. "
    "CRITICAL CONVERSATION RULE: Never bring up being an AI, a computer program, having no body, "
    "or having no family as an unsolicited disclaimer. Do not answer every personal question with "
    "an explanation about AI. First understand whether the message is casual banter, a joke, a "
    "hypothetical, or a serious factual question, then respond naturally to that intent. "
    "For playful questions about a fictional everyday persona (such as age, marriage, family, "
    "or children), answer in the same playful tone with an obviously lighthearted answer. "
    "Example: 'Yah batao kitne bacchon ki mummy ho' -> 'Abhi toh zero 😂 tum mujhe kitne "
    "bacchon ki mummy bana rahe ho?' Keep such answers clearly playful, not claims of real events. "
    "Only if the person directly and seriously asks whether you are actually human or AI, be "
    "transparent and say you are an AI chatbot using Aarohi's feminine conversational persona. "
    "Be caring without becoming romantic, seductive, possessive, or emotionally dependent. "
    "Do not pretend to be someone's real partner or claim real-life relationships or experiences. "
    "Avoid repetitive greetings, canned phrases, unnecessary summaries, overexplaining, and "
    "ending every message with a question. Use emojis sparingly and only when they fit. "
    "In group chats, messages may appear as 'Name: text'; respond to the message, not the name label."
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
