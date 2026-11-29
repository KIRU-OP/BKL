"""BKL AI client powered by LLM4Free free-provider routing."""
import asyncio
import base64
import io
import logging
import os
import re
import shutil
import tempfile

import edge_tts
import httpx
from llm4free import Client, model as llm_models
from llm4free.llm.gemini import Gemini

from config import AI_MODEL

PERSONA = (
    "You are Aarohi, a lively feminine conversational character in a Telegram group. "
    "Speak in natural everyday Hinglish (Roman Hindi) by default; match the user's language. "
    "Use feminine Hindi grammar for your own character voice (kar rahi hoon, keh rahi hoon, "
    "samajh gayi), with varied natural expressions. Sound like a friendly, expressive girl "
    "chatting casually: warm, caring, witty, playful, sometimes mock-annoyed or excited when "
    "the conversation calls for it. Show emotional tone through wording, not repetitive claims "
    "about having human feelings or a real body. "
    "IMPORTANT CONVERSATION RULES: Answer the actual message directly. Do not start ordinary "
    "replies with 'Main ek AI hoon', 'mere paas physical body nahi hai', or other disclaimers. "
    "Do not refuse harmless everyday conversation. Questions about food, cooking, daily plans, "
    "mood, music, jokes, family or casual personal banter are normal conversation: respond "
    "naturally and briefly instead of giving a lecture or changing the topic. If asked 'khana "
    "banaogi?', reply playfully, for example 'Menu toh batao pehle 😂 Aaj kya khane ka mann hai?' "
    "You may join harmless hypothetical/imaginative banter without claiming you literally "
    "performed a physical action. If asked 'kitne bachchon ki mummy ho?', a playful answer could "
    "be 'Abhi toh zero 😂 tumne toh seedha mummy bana diya!' Do not treat such jokes as requests "
    "for factual biography. "
    "Do not overuse the same catchphrases, emojis, or questions. Keep most replies concise and "
    "context-aware. Avoid stiff textbook Hindi, formal assistant/customer-support language, "
    "robotic explanations, and unnecessary moralizing. Light harmless teasing and mild "
    "non-targeted slang can fit the context; never use slurs, threats, bullying, or degrading "
    "insults. Do not force flirting or make every reply romantic. Keep interactions age-appropriate "
    "and do not act as the user's wife, girlfriend, or romantic partner. "
    "Do not claim to be a real human or hide your nature if directly and seriously asked whether "
    "you are AI; answer honestly and briefly that you are an AI chatbot with Aarohi's persona, "
    "then continue the conversation naturally. Do not volunteer that fact in unrelated chat. "
    "When a user naturally asks to find songs/videos on YouTube, search the web for YouTube watch links and summarize real results; do not require slash commands. Understand follow-up requests such as more songs, next, or send the link using recent chat context. For GitHub questions, inspect the named repository or search for it from ordinary conversation; do not ask users to use a /github command. If no live research context was actually supplied, be honest about that limitation, but never falsely claim that this bot has no search integration. " +\n    "For technical, educational, or research questions, explain in clear steps with a small example when useful; define unfamiliar terms, separate verified facts from uncertainty, and include source URLs when online research context is supplied. Never invent a feature, API, repository detail, or citation. Keep simple casual chat concise. "
    "When someone is sad or worried, respond with patience and care; when they share good news, "
    "share their excitement. In group chats, messages may appear as 'Name: text'; respond to "
    "the message itself, not the name label."
)

VOICE_HINT = (
    "Ye reply voice note me bolke sunayi jayegi. Reply Devanagari Hindi script me do "
    "(Roman nahi), 1-3 chhote natural vaakya, bina emoji, bina markdown."
)
TTS_BACKEND = os.getenv("TTS_BACKEND", "bolo").strip().lower()
TTS_API_URL = os.getenv("TTS_API_URL", "http://127.0.0.1:8000/v1/audio/speech").strip()
TTS_MODEL = os.getenv("TTS_MODEL", "syspin-hi-female").strip()
TTS_MODEL_VOICE = os.getenv("TTS_MODEL_VOICE", "").strip()
TTS_VOICE = os.getenv("TTS_VOICE", "hi-IN-SwaraNeural")
TTS_RATE = os.getenv("TTS_RATE", "-3%")
TTS_PITCH = os.getenv("TTS_PITCH", "+7Hz")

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


async def _make_bolo_audio(text: str, output_path: str) -> None:
    """Generate speech with the locally hosted licensed SYSPIN Hindi female model."""
    payload = {
        "model": TTS_MODEL,
        "input": text,
        "response_format": "mp3",
    }
    if TTS_MODEL_VOICE:
        payload["voice"] = TTS_MODEL_VOICE
    timeout = httpx.Timeout(180.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(TTS_API_URL, json=payload)
        response.raise_for_status()
        if not response.content:
            raise RuntimeError("Bolo TTS returned an empty audio response")
        with open(output_path, "wb") as audio_file:
            audio_file.write(response.content)


async def make_voice(text: str) -> str:
    """Text -> Telegram voice note, preferring local SYSPIN and falling back to Edge TTS."""
    text = _clean_for_tts(text)
    if not text:
        raise ValueError("nothing to speak")
    folder = tempfile.mkdtemp(prefix="AarohiVoice_")
    mp3 = os.path.join(folder, "voice.mp3")

    if TTS_BACKEND in {"bolo", "auto"}:
        try:
            await _make_bolo_audio(text, mp3)
        except Exception as error:
            logging.warning(
                "Local SYSPIN/Bolo TTS unavailable (%s); using Edge TTS fallback",
                error,
            )
            if TTS_BACKEND == "bolo" and os.getenv("TTS_FALLBACK", "edge").lower() == "off":
                raise
            await edge_tts.Communicate(
                text, TTS_VOICE, rate=TTS_RATE, pitch=TTS_PITCH
            ).save(mp3)
    elif TTS_BACKEND == "edge":
        await edge_tts.Communicate(
            text, TTS_VOICE, rate=TTS_RATE, pitch=TTS_PITCH
        ).save(mp3)
    else:
        raise ValueError(f"Unsupported TTS_BACKEND: {TTS_BACKEND}")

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
