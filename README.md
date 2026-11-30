# BKL / Aera Telegram Bot

Aera is a Telegram group-management and utility bot built with **Python, Pyrogram 2.x, and MongoDB**. This repository contains the BKL adaptation of compatible GojoRobot features, rewritten for Aera's asynchronous runtime and MongoDB storage.

- Repository: https://github.com/KIRU-OP/BKL
- License: GNU GPL-3.0 (see [LICENSE](LICENSE))
- Migration tracker: [aera_migration.md](aera_migration.md)

## Features

- Group administration and moderation: ban, mute, kick, warn, purge, locks, anti-flood, approvals, reports, and logs.
- Group tools: notes (text and Telegram media), custom filters, rules, blacklist, sticker blacklist, welcome and goodbye messages.
- Bot-wide moderation: owner-managed global bans and ignored users.
- Federations and verified user-to-group connections.
- AFK status, karma, profiles, and user information.
- AI chat, image generation, text-to-speech, and optional speech-to-text.
- Utilities: translation, weather, Wikipedia, anime lookup, geocoding, math, time zones, Pokémon lookup, paste, ZIP tools, sticker inspection, and more.

Use `/help` in Telegram for the commands available in the current build. Some integrations require optional provider configuration.

## Requirements

- Python 3.10 or newer (Python 3.12 recommended)
- MongoDB connection string
- Telegram API ID and API hash
- Telegram bot token
- FFmpeg system binary for OGG/Opus voice-note conversion (optional but recommended)

## Install

```bash
git clone https://github.com/KIRU-OP/BKL.git
cd BKL

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

cp sample.env .env

# Optional: install the FFmpeg system binary on Debian/Ubuntu
sudo apt-get update && sudo apt-get install -y ffmpeg
```

Edit `.env` and fill in the required values:

- `API_ID`
- `API_HASH`
- `BOT_TOKEN`
- `OWNER_ID`
- `MONGO_URL`

Keep `.env` private. Never commit or share Telegram tokens, API keys, or database credentials.

Optional API integrations are disabled until configured. See `sample.env` for the OMDb, Alpha Vantage, wallpaper, speech-to-text, and text-to-speech settings.

## Run

Activate the virtual environment, then start Aera in the foreground:

```bash
source .venv/bin/activate
python -m aera
```

You can also use the included launcher:

```bash
bash start
```

Stop the bot with `Ctrl+C`. For a server deployment that must restart automatically, use your VPS service manager (for example, systemd) rather than keeping an interactive terminal session open. Before deployment, run `python -m aera.diagnostics` to verify the private configuration, MongoDB, Telegram bot login, indexes, and all active module imports without starting update polling.

## Voice setup

Aera can use the licensed IISc SYSPIN Hindi female voice through the local Bolo TTS server. Setup, attribution, and configuration are documented in [docs/VOICE_SETUP.md](docs/VOICE_SETUP.md). Keep the local speech API bound to localhost; do not expose it publicly.

## Security notes

- Global bans and global ignored-user controls are restricted to the configured `OWNER_ID`.
- Group moderation commands check actor and bot permissions before taking action.
- ZIP extraction is size-limited and rejects unsafe paths and symbolic links.
- Telegram-triggered arbitrary Python execution and shell commands are intentionally disabled.
- Remote command proxying through group connections is not enabled.

## Migration status

The upstream file inventory, SQL-to-MongoDB mapping, helper audit, and outstanding parity work are tracked in [aera_migration.md](aera_migration.md). A green GitHub Actions run checks Python compilation and the pinned Pyrogram API surface; it does not replace live Telegram/MongoDB testing.

## License and attribution

BKL / Aera is distributed under the GNU General Public License v3.0. Compatible upstream GojoRobot-derived adaptations retain attribution in their source files. See [LICENSE](LICENSE) for the full license text.
