from os import getenv

from dotenv import load_dotenv

load_dotenv()

# --- Telegram ---
API_ID = int(getenv("API_ID", "14050586"))
API_HASH = getenv("API_HASH", "42a60d9c657b106370c79bb0a8ac560c")
BOT_TOKEN = getenv("BOT_TOKEN", None)
OWNER_ID = int(getenv("OWNER_ID", "5465943450"))
OWNER_USERNAME = getenv("OWNER_USERNAME", "ll_deadly_venom_ll")
SUPPORT_GRP = getenv("SUPPORT_GRP", "kiru_bots")
UPDATE_CHNL = getenv("UPDATE_CHNL", "about_deadly_venom")

# --- Database ---
MONGO_URL = getenv("MONGO_URL", None)

# --- AI ---
# LLM4Free auto-selects an available free chat provider by default.
AI_MODEL = getenv("AI_MODEL", "auto")
# Legacy image-generation endpoint (kept separate from chatbot text).
ELITE_API_KEY = getenv("ELITE_API_KEY", "theelitekey")
ELITE_BASE_URL = getenv("ELITE_BASE_URL", "https://elite-llms.vercel.app/v1")
