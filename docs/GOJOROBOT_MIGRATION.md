# GojoRobot Feature Port Plan

Target: migrate compatible GojoRobot features into the existing `aera` package without replacing Aera's current chatbot, AI, MongoDB, or startup behavior.

## Source and compatibility

- Source: https://github.com/shreyashrangrej/GojoRobot
- Source license: GNU GPL-3.0.
- Target BKL license: GNU GPL-3.0.
- Preserve the source attribution and GPL-3.0 notices when adapting code.
- GojoRobot is built around python-telegram-bot 12.x handlers, with additional Pyrogram/Telethon clients and SQLAlchemy/PostgreSQL plus MongoDB.
- Aera currently uses Pyrogram 2.x async handlers and Motor/MongoDB. Source modules cannot safely be copied as-is; handlers, permissions, callbacks, and persistence need porting.

## Feature groups to migrate

### Group administration and moderation
- Admin tools: promote/demote, admin titles and permission checks.
- AFK status and AFK mentions/replies.
- Anti-flood controls.
- Approvals and trusted users.
- Ban, kick, mute, unmute, warnings, and global bans.
- Blacklists for users, words, and stickers.
- Locks and per-chat restrictions.
- Welcome/goodbye messages and rules.
- Notes, filters, custom filters, reporting, purge, cleaner, and message logging.
- Federation management and chat connection settings.
- Night mode and scheduled chat restrictions.
- Tag-all and user information.

### Utility and information modules
- Anime lookup, Pokémon lookup, wallpaper/image search, Wikipedia, IMDb, translation, currency conversion, weather, time, math, speed tests, and common-chat lookup.
- Stickers, text formatting, reactions, fun commands, and truth/dare content.
- Paste and ZIP utilities.
- Song/music lookup and lyrics, subject to provider/API availability.

### AI, speech, and developer tools
- Chatbot and multilingual AI helpers.
- Speech-to-text and text-to-speech integrations.
- Voice-chatbot integration, after replacing broken or unavailable endpoints with maintained providers.
- Backup and database cleanup tools.
- Debugging and diagnostics.

## Porting rules

1. Keep the existing Aera Pyrogram 2.x client and async startup.
2. Keep MongoDB/Motor as the primary persistence layer; do not add PostgreSQL/SQLAlchemy solely to copy the legacy implementation.
3. Port each module to Pyrogram filters and async handlers, with Mongo collections and indexes where persistence is required.
4. Re-check admin rights and ownership on every privileged command; fail closed if permissions cannot be verified.
5. Do not import legacy eval/shell/remote-command execution as unrestricted features. Any diagnostic functionality must be tightly owner-authorized, allowlisted, and audited.
6. Preserve existing Aera chatbot/AI behavior and avoid duplicate handlers or conflicting command names.
7. Add modules in small groups, validate imports and syntax, then run isolated tests before enabling them by default.
8. Keep original project credits and GPL-3.0 licensing notices in the resulting distribution.

## Status

- [x] Inspect source repository structure, module inventory, dependencies, and license.
- [x] Confirm target package and runtime architecture.
- [x] Port AFK status and mention notifications to `aera/modules/afk.py` using Pyrogram 2.x and MongoDB/Motor.\n- [x] Port configurable anti-flood protection to `aera/modules/antiflood.py` with admin-only settings and temporary mutes.\n- [x] Add MongoDB-backed ban, unban, kick, mute, unmute, and warning commands in `aera/modules/moderation.py`.\n- [x] Add configurable group welcome messages in `aera/modules/welcome.py`.\n- [x] Add MongoDB-backed group notes (`/save`, `/get`, `/clear`, `/notes`) in `aera/modules/notes.py`.\n- [x] Add locks, custom text filters, word/user blacklist, approval allowlist, rules, admin reporting and user info in `aera/modules/group_extras.py`.\n- [x] Add safe calculator and timezone commands in `aera/modules/utilities.py`.\n- [x] Add Telegram speech-to-text command (`/transcribe` and `/stt`) using an OpenAI-compatible Whisper transcription endpoint; existing Bolo/Edge text-to-speech remains unchanged.\n- [ ] Port remaining moderation and group-management modules (logging, night mode, federation, advanced approval/join-request workflows).
- [ ] Port utility and information modules.
- [ ] Port remaining AI and voice-chatbot modules.
- [ ] Reconcile configuration and dependencies.
- [ ] Run import, syntax, and integration checks.


## Speech-to-text configuration

The new `aera/modules/speech_to_text.py` module is auto-loaded by Aera's module discovery.
Reply to a Telegram voice note or audio file with `/transcribe` (alias: `/stt`).
The module downloads the replied media temporarily, submits it as multipart audio to an
OpenAI-compatible transcription endpoint, sends the recognized text, and removes the
temporary download.

Set these environment variables in the bot's `.env`:

```env
STT_API_URL=https://YOUR_TRANSCRIPTION_HOST/v1/audio/transcriptions
STT_API_KEY=
STT_MODEL=whisper-1
STT_LANGUAGE=
STT_MAX_FILE_MB=20
STT_TIMEOUT=180
```

`STT_API_URL` is required. The endpoint must accept the standard OpenAI Whisper
transcriptions request and return JSON containing a `text` field. Keep API keys private.
The module is committed but has not yet been tested against a live transcription provider.


## Central MongoDB database layout

All Gojo-style feature collections are registered in `aera/database/gojo.py`.
The bot creates their indexes at startup before importing message handlers.
Existing MongoDB data is kept in place; this change does not rename or drop
collections.

| Collection | Stored data |
| --- | --- |
| `gojo_afk` | User AFK reason and start time |
| `gojo_antiflood_settings` | Per-group flood protection configuration |
| `gojo_antiflood_events` | Recent message timestamps used by flood detection |
| `gojo_warns` | Per-group warning count and warning history |
| `gojo_welcome` | Per-group welcome template |
| `gojo_notes` | Named group notes and creator IDs |
| `gojo_group_settings` | Locks and group rules |
| `gojo_custom_filters` | Group keyword/reply filters |
| `gojo_blacklist` | Blocked users and words |
| `gojo_approvals` | Per-group approved user IDs |
| `ai_chats` | Chatbot enabled state, model selection, and conversation memory |
| `gojo_reports` | Reports, reporter/target IDs, reason, and notification result |
| `gojo_user_profiles` | User profile snapshots from info commands |
| `gojo_action_logs` | Reserved audit trail for moderation/configuration actions |
| `gojo_speech_logs` | Speech-to-text request metadata (not transcript contents) |
| `gojo_utility_logs` | Reserved usage history for utility commands |

The bot uses the existing `MONGO_URL` and `Anonymous` Motor database. No new
database credentials are needed. Speech history deliberately stores metadata
only, not recognized speech text. Existing feature collections are not wiped.
