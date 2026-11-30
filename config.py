from os import getenv

from dotenv import load_dotenv

load_dotenv()

# --- Telegram ---
API_ID = int(getenv("API_ID", "0"))
API_HASH = getenv("API_HASH", "")
BOT_TOKEN = getenv("BOT_TOKEN", None)
OWNER_ID = int(getenv("OWNER_ID", "0"))
OWNER_USERNAME = getenv("OWNER_USERNAME", "")
SUPPORT_GRP = getenv("SUPPORT_GRP", "kiru_bots")
UPDATE_CHNL = getenv("UPDATE_CHNL", "about_deadly_venom")

# --- Database ---
MONGO_URL = getenv("MONGO_URL", None)

# --- AI ---
# LLM4Free automatically selects an available provider when set to "auto".
AI_MODEL = getenv("AI_MODEL", "auto").strip() or "auto"
# Ignore the old Elite-only model name if it remains in an existing .env file.
if AI_MODEL.lower() == "gpt-5.6-luna":
    AI_MODEL = "auto"

# Optional API integrations (leave empty to disable the command).
OMDB_API_KEY = getenv("OMDB_API_KEY", "").strip()
ALPHAVANTAGE_API_KEY = getenv("ALPHAVANTAGE_API_KEY", "").strip()
WALLPAPER_API_KEY = getenv("WALLPAPER_API_KEY", "").strip()
GOOGLE_API_KEY = getenv("GOOGLE_API_KEY", "").strip()
GOOGLE_CSE_ID = getenv("GOOGLE_CSE_ID", "").strip()
