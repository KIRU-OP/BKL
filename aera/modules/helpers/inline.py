from pyrogram.types import InlineKeyboardButton

from config import SUPPORT_GRP, UPDATE_CHNL
from aera import OWNER, aera


def _channel_url(username: str) -> str:
    return f"https://t.me/{username.lstrip('@')}"


BOT_URL = f"https://t.me/{aera.username}"
ADD_BOT_URL = f"{BOT_URL}?startgroup=true"
SUPPORT_URL = _channel_url(SUPPORT_GRP)
UPDATES_URL = _channel_url(UPDATE_CHNL)

DEV_OP = [
    [InlineKeyboardButton(text="• ᴀᴅᴅ ᴍᴇ ᴛᴏ ɢʀᴏᴜᴘ •", url=ADD_BOT_URL)],
    [
        InlineKeyboardButton(text="ʜᴇʟᴘ", callback_data="HELP"),
        InlineKeyboardButton(text="ᴀʙᴏᴜᴛ", callback_data="ABOUT"),
        InlineKeyboardButton(text="sᴏᴜʀᴄᴇ", callback_data="SOURCE"),
    ],
    [
        InlineKeyboardButton(text="ᴏᴡɴᴇʀ", user_id=OWNER),
        InlineKeyboardButton(text="ᴜᴘᴅᴀᴛᴇs", url=UPDATES_URL),
        InlineKeyboardButton(text="sᴜᴘᴘᴏʀᴛ", url=SUPPORT_URL),
    ],
]

PNG_BTN = [
    [InlineKeyboardButton(text="😍 ᴀᴅᴅ ᴍᴇ ᴛᴏ ɢʀᴏᴜᴘ 😍", url=ADD_BOT_URL)],
    [InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE")],
]

BACK = [[InlineKeyboardButton(text="⦿ ʙᴀᴄᴋ ⦿", callback_data="BACK")]]

ADMIN_HELP_BTN = [
    [
        InlineKeyboardButton(text="/promote", callback_data="ADMIN_CMD_PROMOTE"),
        InlineKeyboardButton(text="/demote", callback_data="ADMIN_CMD_DEMOTE"),
        InlineKeyboardButton(text="/adminlist", callback_data="ADMIN_CMD_ADMINLIST"),
        InlineKeyboardButton(text="/admincache", callback_data="ADMIN_CMD_ADMINCACHE"),
    ],
    [
        InlineKeyboardButton(text="/anonadmin", callback_data="ADMIN_CMD_ANONADMIN"),
        InlineKeyboardButton(text="/adminerror", callback_data="ADMIN_CMD_ADMINERROR"),
    ],
    [
        InlineKeyboardButton(text="⦿ Back ⦿", callback_data="BACK_HELP"),
        InlineKeyboardButton(text="⦿ Close ⦿", callback_data="CLOSE"),
    ],
]

ADMIN_COMMAND_BACK = [[
    InlineKeyboardButton(text="⦿ Admin Commands ⦿", callback_data="HELP_ADMIN"),
    InlineKeyboardButton(text="⦿ Close ⦿", callback_data="CLOSE"),
]]

HELP_BTN = [
    [
        InlineKeyboardButton(text="🛡 ᴀᴅᴍɪɴ", callback_data="HELP_ADMIN"),
        InlineKeyboardButton(text="⚙️ ᴍᴏᴅᴇʀᴀᴛɪᴏɴ", callback_data="HELP_MOD"),
        InlineKeyboardButton(text="🌊 ᴀɴᴛɪғʟᴏᴏᴅ", callback_data="HELP_ANTIFLOOD"),
        InlineKeyboardButton(text="👋 ᴡᴇʟᴄᴏᴍᴇ", callback_data="HELP_WELCOME"),
    ],
    [
        InlineKeyboardButton(text="💤 ᴀғᴋ", callback_data="HELP_AFK"),
        InlineKeyboardButton(text="📝 ɴᴏᴛᴇs & ғɪʟᴛᴇʀs", callback_data="HELP_NOTES"),
        InlineKeyboardButton(text="🤖 ᴄʜᴀᴛʙᴏᴛ", callback_data="CHATBOT_CMD"),
        InlineKeyboardButton(text="🎙 sᴘᴇᴇᴄʜ", callback_data="HELP_SPEECH"),
    ],
    [
        InlineKeyboardButton(text="🧰 ᴛᴏᴏʟs", callback_data="TOOLS_DATA"),
        InlineKeyboardButton(text="🎉 ғᴜɴ & ᴇxᴛʀᴀs", callback_data="HELP_EXTRAS"),
    ],
    [
        InlineKeyboardButton(text="⦿ ʙᴀᴄᴋ ⦿", callback_data="BACK"),
        InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE"),
    ],
]

CLOSE_BTN = [[InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE")]]

CHATBOT_ON = [[
    InlineKeyboardButton(text="ᴇɴᴀʙʟᴇ", callback_data="addchat"),
    InlineKeyboardButton(text="ᴅɪsᴀʙʟᴇ", callback_data="rmchat"),
]]

MUSIC_BACK_BTN = [[InlineKeyboardButton(text="sᴏᴏɴ", callback_data="soom")]]

S_BACK = [[
    InlineKeyboardButton(text="⦿ ʙᴀᴄᴋ ⦿", callback_data="SBACK"),
    InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE"),
]]

CHATBOT_BACK = [[
    InlineKeyboardButton(text="⦿ ʙᴀᴄᴋ ⦿", callback_data="CHATBOT_BACK"),
    InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE"),
]]

HELP_START = [[
    InlineKeyboardButton(text="« ʜᴇʟᴘ »", callback_data="HELP"),
    InlineKeyboardButton(text="🐳 ᴄʟᴏsᴇ 🐳", callback_data="CLOSE"),
]]

HELP_BUTN = [[
    InlineKeyboardButton(text="« ʜᴇʟᴘ »", url=f"{BOT_URL}?start=help"),
    InlineKeyboardButton(text="⦿ ᴄʟᴏsᴇ ⦿", callback_data="CLOSE"),
]]

ABOUT_BTN = [
    [InlineKeyboardButton(text="« ʜᴇʟᴘ »", callback_data="HELP")],
    [InlineKeyboardButton(text="❄️ sᴏᴜʀᴄᴇ", callback_data="SOURCE")],
    [InlineKeyboardButton(text="🍾 ᴏᴡɴᴇʀ 🍾", user_id=OWNER)],
    [InlineKeyboardButton(text="🐳 ᴜᴘᴅᴀᴛᴇs", url=UPDATES_URL)],
    [InlineKeyboardButton(text="✨ ꜱᴜᴘᴘᴏʀᴛ", url=SUPPORT_URL)],
    [InlineKeyboardButton(text="⦿ ʙᴀᴄᴋ ⦿", callback_data="BACK")],
]
