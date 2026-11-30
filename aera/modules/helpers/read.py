from config import OWNER_USERNAME, SUPPORT_GRP
from aera import aera

START = f"""
✨ **Welcome to {aera.name}!**

A little space for good conversations, interesting moments, and endless fun.

Take your time, explore around, and make yourself comfortable. ♡

🌷 Glad to have you here!

💬 Tap the HELP button to explore commands.
"""

HELP_READ = f"""
<b>ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ {aera.name} ʜᴇʟᴘ</b>

Select a category below to view its commands.

<b>Available categories</b>
🛡 Admin and group management
⚙️ Moderation and protection
👋 Welcome and goodbye
💤 AFK
📝 Notes and filters
🤖 Chatbot
🎙 Speech tools
🧰 Tools and utilities
🎉 Fun and extras

Use the buttons below to open a category.
<b>©️ @{OWNER_USERNAME or 'Aera'}</b>
"""

TOOLS_DATA_READ = f"""
<u>**ᴛᴏᴏʟs ғᴏʀ {aera.name} ᴀʀᴇ:**</u>
**➻ ᴜsᴇ /repo ғᴏʀ ɢᴇᴛᴛɪɴɢ sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ!**
**──────────────**
**➻ ᴜsᴇ /ping ғᴏʀ ᴄʜᴇᴄᴋɪɴɢ ᴛʜᴇ ᴘɪɴɢ ᴏғ {aera.name}**
**──────────────**
**➻ ᴜsᴇ /id ᴛᴏ ɢᴇᴛ ʏᴏᴜʀ ᴜsᴇʀ ɪᴅ, ᴄʜᴀᴛ ɪᴅ ᴀɴᴅ ᴍᴇssᴀɢᴇ ɪᴅ ᴀʟʟ ɪɴ ᴀ sɪɴɢʟᴇ ᴍᴇssᴀɢᴇ.**
**──────────────**
**➻ /math OR /calc — sᴀғᴇ ᴀʀɪᴛʜᴍᴇᴛɪᴄ**
**➻ /factor — ᴘʀɪᴍᴇ ғᴀᴄᴛᴏʀɪᴢᴀᴛɪᴏɴ**
**➻ /sin /cos /tan /arcsin /arccos /arctan**
**➻ /abs /log — ᴍᴀᴛʜ ғᴜɴᴄᴛɪᴏɴs**
**➻ /time [timezone] — ᴛɪᴍᴇ ɪɴ ᴀ ᴛɪᴍᴇᴢᴏɴᴇ**
**──────────────**
<b>||©️ @{OWNER_USERNAME or 'Aera'}||</b>
"""

CHATBOT_READ = f"""
<u>**ᴄᴏᴍᴍᴀɴᴅs ғᴏʀ {aera.name}**</u>
**➻ ᴜsᴇ /chatbot ᴛᴏ ᴇɴᴀʙʟᴇ/ᴅɪsᴀʙʟᴇ ᴛʜᴇ ᴄʜᴀᴛʙᴏᴛ.**
**๏ ɴᴏᴛᴇ ➻ ᴛʜᴇ ᴀʙᴏᴠᴇ ᴄᴏᴍᴍᴀɴᴅ ғᴏʀ ᴄʜᴀᴛʙᴏᴛ ᴡᴏʀᴋ ɪɴ ɢʀᴏᴜᴘ ᴏɴʟʏ!!**
**───────────────**
<b>||©️ @{OWNER_USERNAME or 'Aera'}||</b>
"""

SOURCE_READ = f"""**ʜᴇʏ! ᴛʜɪs ɪs {aera.name} sᴏᴜʀᴄᴇ ᴄᴏᴅᴇ.**

[Open the Aera source repository](https://github.com/KIRU-OP/BKL)

You can fork the repository and review its license before reusing or modifying the code.

For help, visit the [support group](https://t.me/{SUPPORT_GRP}).

**©️ @{OWNER_USERNAME or 'Aera'}**"""

ADMIN_COMMANDS = {
    "PROMOTE": """<b>/promote</b> <code>&lt;reply/username/mention/userid&gt;</code>

Promote a user to group administrator.

<b>Usage:</b> Reply to a user's message or provide their username, mention, or user ID.
<b>Permission:</b> You must have permission to add administrators.""",
    "DEMOTE": """<b>/demote</b> <code>&lt;reply/username/mention/userid&gt;</code>

Demote a group administrator.

<b>Usage:</b> Reply to the administrator's message or provide their username, mention, or user ID.
<b>Permission:</b> You must have permission to add administrators.""",
    "ADMINLIST": """<b>/adminlist</b>

List the administrators in the current chat.""",
    "ADMINCACHE": """<b>/admincache</b>

Refresh the local administrator cache so newly changed admin status and permissions are checked again.""",
    "ANONADMIN": """<b>/anonadmin</b> <code>&lt;yes/no/on/off&gt;</code>

Allow or disallow anonymous administrators to use commands without the usual permission check.

<b>Note:</b> Enabling this is not recommended.""",
    "ADMINERROR": """<b>/adminerror</b> <code>&lt;yes/no/on/off&gt;</code>

Control whether error messages are sent when regular users try to use administrator commands.

<b>Default:</b> on.""",
}

ADMIN_READ = f\"\"\"<b>ADMIN</b>

Make it easy to promote and demote users with the admin module.

Select a command button below to view its usage and details.

<b>Admin commands:</b>
/promote — Promote a user.
/demote — Demote a user.
/adminlist — List the admins in the current chat.
/admincache — Refresh the admin cache.
/anonadmin yes|no|on|off — Configure anonymous admin access.
/adminerror yes|no|on|off — Configure admin command error messages.

Admin status is cached locally to reduce unnecessary Telegram requests. After manually promoting or demoting an administrator, use /admincache to refresh the cache immediately.

Use admin commands only if you have the required Telegram permissions.\"\"\"

ABOUT_READ = f"""
**➻ {aera.name} ɪs ᴀɴ ᴀɪ ʙᴀsᴇᴅ ᴄʜᴀᴛ-ʙᴏᴛ.**
**➻ ʜᴇʟᴘs ʏᴏᴜ ɪɴ ᴀᴄᴛɪᴠᴀᴛɪɴɢ ʏᴏᴜʀ ɢʀᴏᴜᴘs.**
**➻ ᴡʀɪᴛᴛᴇɴ ɪɴ [ᴘʏᴛʜᴏɴ](https://www.python.org) ᴡɪᴛʜ [ᴍᴏɴɢᴏ-ᴅʙ](https://www.mongodb.com) ᴀs ᴀ ᴅᴀᴛᴀʙᴀsᴇ**
**──────────────**
**➻ ᴄʟɪᴄᴋ ᴏɴ ᴛʜᴇ ʙᴜᴛᴛᴏɴs ɢɪᴠᴇɴ ʙᴇʟᴏᴡ ғᴏʀ ʙᴀsɪᴄ ʜᴇʟᴘ ᴀɴᴅ ɪɴғᴏ ᴀʙᴏᴜᴛ [{aera.name}](https://t.me/{aera.username})**
"""


HELP_PAGES = {
    "HELP_ADMIN": f"""<b>ADMIN & GROUP MANAGEMENT</b>

/admins — List group admins
/promote — Promote a member
/demote — Demote an admin
/pin — Pin a replied message
/unpin — Unpin the current message
/invitelink — Get group invite link
/setgtitle — Change group title
/setgpic — Set group photo (reply to photo)
/delgpic — Remove group photo
/setdescription — Set group description
/title — Set a custom admin title
/setlog channel_id — Connect moderation logs
/logchannel — Show the current log channel
/unsetlog — Disconnect moderation logs
/admincache — Refresh and list current group admins""",
    "HELP_MOD": f"""<b>MODERATION</b>

/ban — Ban a member
/tempban — Temporarily ban a member (minutes)
/unban — Unban a member
/mute — Mute a member
/tempmute, /tmute — Temporarily mute a member (30m, 2h, 1d; max 7 days)
/unmute — Unmute a member
/gban user_id [reason] — Owner-only global ban
/ungban user_id — Remove a global ban
/gbanlist — List recent global bans (owner only)\n/ignore user_id [reason] — Owner-only global ignore\n/notice user_id — Remove a global ignore\n/ignoredlist — List ignored users (owner only)
/newfed name — Create a federation (group owner)
/joinfed id — Connect a group (group owner)
/leavefed — Disconnect this group (group owner)
/fedinfo — Show federation details\n/fedtransfer user_id — Transfer federation ownership to a connected-group owner
/fedpromote /feddemote — Manage federation admins
/fedban /fedunban — Federation-wide ban management
/connect [group_id] — Connect your account to a group
/connection — Show your connected group
/disconnect — Remove your connection\n/connectionhistory [1-20] — View your recent connection history\n/clearconnectionhistory — Delete your connection history
/allowconnect yes|no — Allow members to connect
/approve, /unapprove — Manage trusted members\n/approval — Check a member's approval status\n/approved — List approved members\n/unapproveall confirm — Group-owner-only removal of all approvals\n/report — Report a replied message with a reason\n/reporting on|off — Admins control group reports; users control private notifications\n/kick — Remove a member
/warn — Warn a member
/warns — Check warnings
/resetwarns — Reset warnings
/setwarnlimit 2-10 — Set the warning threshold\n/strongwarn on|off — Ban or kick when warning limit is reached\n/warnfilter keyword [reason] — Add an automatic warning trigger\n/warnstop keyword — Remove a warning trigger\n/warnfilters — List warning triggers
/blacklist [list] — List entries; add a user or word\n/unblacklist user|word value — Remove a blacklist entry\n/blackliststicker — Block a replied sticker
/unblackliststicker — Remove sticker block\n/listblacklistedstickers — List this group's blocked stickers
/karma — Show karma or group leaderboard
/del — Delete a replied message
/purge [count] — Delete up to 100 messages from a replied message
/lock — Lock a group permission
/unlock — Unlock a group permission
/locks — View lock settings\n/rules — View group rules\n/setrules — Set group rules (admins only)\n/clearrules — Clear group rules (admins only)

Use the relevant command with a user reply or user ID where required.""",
    "HELP_ANTIFLOOD": f"""<b>ANTI-FLOOD & PROTECTION</b>

/antiflood on — Enable anti-flood
/antiflood off — Disable anti-flood
/antiflood limit 8 — Set message limit\n/disable command — Disable a command for non-admins\n/enable command — Re-enable a command\n/disabled — List disabled commands\n/cleanblue on|off — Clean command messages after processing\n/ignoreblue command — Keep a command message in chat\n/unignoreblue command — Remove a cleanup exception\n/listblue — List cleanup exceptions\n/globalignoreblue, /globalunignoreblue — Owner-only global cleanup exemptions\n/globalblue — List global cleanup exemptions

Flood detection helps protect groups from repeated messages.""",
    "HELP_WELCOME": f"""<b>WELCOME</b>

/welcome — View welcome settings
/setwelcome — Set text or reply to media with a welcome template
/resetwelcome — Reset welcome message
/goodbye — View goodbye message\n/setgoodbye text — Configure text or reply to media with a goodbye template\n/delgoodbye — Disable goodbye message\n/cleanservice on|off — Clean join/leave service messages when delete rights are available

Welcome commands may require group-admin permissions.""",
    "HELP_AFK": f"""<b>AFK</b>

/afk [reason] — Set your AFK status
/back — Remove AFK status

The bot can notify others when you are away.""",
    "HELP_NOTES": f"""<b>NOTES & FILTERS</b>

/save name [text] — Save text/media notes and safe URL buttons
/get name — Retrieve a note
/notes — List saved notes
/clear name — Delete a note\n/removeallnotes confirm — Group-owner-only removal of all notes
/filter keyword — Save a text/media reply with safe URL buttons\n/filters — List custom filters
/stop keyword — Remove a filter""",
    "HELP_SPEECH": f"""<b>SPEECH TOOLS</b>

/stt — Convert a replied voice message to text
/tts — Convert text or a replied message to audio

Reply to the relevant voice or text message.""",
    "HELP_EXTRAS": f"""<b>GROUP EXTRAS & UTILITIES</b>

/id — Show user, chat and message IDs
/setme text — Save your personal about text
/me [user] — View an about text
/setbio text — Save your personal bio
/bio [user] — View a bio
/gifid — Get the file ID of a replied GIF
/ping — Check bot response time\n/pingall — Owner-only external service latency checks
/repo — Show the source repository
/math or /calc — Safely calculate arithmetic expressions\n/simplify, /derive, /integrate, /zeroes — Symbolic algebra and calculus\n/tangent, /area — Tangent line and bounded area calculations
/factor — Prime-factor an integer
/sin, /cos, /tan — Trigonometric functions (radians)
/arcsin, /arccos, /arctan — Inverse trigonometric functions
/abs — Absolute value
/log — Natural logarithm
/time [timezone] — Show time (defaults to Asia/Kolkata)
/timezones <keyword> — Search timezone names
/gps <place> — Find coordinates and a Google Maps link
/wiki <query> — Search Wikipedia\n/google <query> — Search Google (Custom Search API keys required)\n/github username — Show a public GitHub profile
/weather or /wttr <city> — Current weather
/ud <word> — Urban Dictionary definition
/anime <name> — Anime information
/airing <name> — Next anime episode
/tr <target> or /tr <source>-<target> — Translate text or a replied message
/echo text — Repeat text as a group administrator (plain text)\n/markdownhelp — Telegram formatting examples
/stickerid — Get the ID of a replied sticker\n/stickerinfo — Show replied sticker metadata\n/stickerpack — Show metadata for the replied sticker's pack
/getsticker — Export a replied sticker as a file
/zip — Compress a replied file (20 MB max)
/unzip — Safely extract a replied ZIP
/pokedex <name> — Pokemon information and stats
/paste <text> — Create a shareable text paste (30,000 characters max)
/imdb <name> — Movie and series details (OMDb key)
/cash amount FROM TO — Currency conversion (Alpha Vantage key)
/wall <query> — Search wallpapers (AlphaCoders key)
/truth — Get a family-friendly truth prompt
/dare — Get a harmless text-only dare
/roll, /toss — Roll a die or toss a coin
/decide, /8ball — Random answers
/table, /shrug, /rlg, /runs — Fun text replies
/react — Send a random text reaction
/weebify, /shout — Text effects

Arithmetic and symbolic math use bounded operations; arbitrary code execution is disabled.""",
}
\n\nADMIN_COMMAND_PAGES = {\n    "ADMIN_CMD_PROMOTE": ADMIN_COMMANDS["PROMOTE"],\n    "ADMIN_CMD_DEMOTE": ADMIN_COMMANDS["DEMOTE"],\n    "ADMIN_CMD_ADMINLIST": ADMIN_COMMANDS["ADMINLIST"],\n    "ADMIN_CMD_ADMINCACHE": ADMIN_COMMANDS["ADMINCACHE"],\n    "ADMIN_CMD_ANONADMIN": ADMIN_COMMANDS["ANONADMIN"],\n    "ADMIN_CMD_ADMINERROR": ADMIN_COMMANDS["ADMINERROR"],\n}\n