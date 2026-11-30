# Aera Feature Migration

This file tracks the port of features from
[GojoRobot](https://github.com/shreyashrangrej/GojoRobot/tree/main/GojoRobot)
into [BKL](https://github.com/KIRU-OP/BKL).

## Porting rules

- Target package: `aera/`; do not introduce a `GojoRobot/` package.
- Keep Aera naming. Use `aera.py` for the database entry point and
  `aera_migration.md` for this tracker.
- Port behavior, not incompatible framework code. GojoRobot uses legacy
  python-telegram-bot handlers alongside Telethon and Pyrogram; BKL is built
  around async Pyrogram and MongoDB. Handlers, callbacks, and persistence must
  be adapted to BKL's runtime.
- Reuse BKL's existing features where equivalent; do not register duplicate
  handlers or duplicate command names.
- Preserve GojoRobot's GPL-3.0 license and required copyright/attribution
  notices for derived code. Keep the upstream source link visible.
- Add each feature to Help only after its command handler is implemented and
  checked.
- Owner-only developer features must remain owner-restricted. Do not enable
  arbitrary code/shell execution as ordinary group commands.

## Source inventory

The upstream `GojoRobot/modules/` tree contains the following feature files.
This inventory is an audit checklist, not a claim that these features have
already been ported.

### Group administration and moderation
- [ ] admin.py
- [ ] approve.py
- [ ] bans.py
- [ ] blacklist.py
- [ ] blacklist_stickers.py
- [ ] blacklistusers.py
- [ ] cleaner.py
- [ ] connection.py
- [ ] cust_filters.py
- [ ] disable.py
- [ ] feds.py
- [ ] global_bans.py
- [ ] locks.py
- [ ] muting.py
- [ ] purge.py
- [ ] reporting.py
- [ ] rules.py
- [ ] tagall.py
- [ ] warns.py
- [ ] welcome.py

### User, chat, and database features
- [ ] afk.py
- [ ] chatbot.py
- [ ] karma.py
- [ ] notes.py
- [ ] reactions.py
- [ ] users.py
- [ ] userinfo.py
- [ ] dbcleanup.py
- [ ] log_channel.py

### AI, language, and voice
- [ ] __aifunctions__.py.txt
- [ ] __aimultilanguage.py
- [ ] chatbot.py (reconcile with BKL's MongoDB chatbot; no duplicate handlers)
- [ ] gtranslator.py
- [ ] __speachtotext.py
- [ ] __texttospeech.py
- [ ] VoiceChatbot.py

### Search, information, and utilities
- [ ] __google.py
- [ ] __gps.py
- [ ] __imdb.py
- [ ] __tools.py
- [x] __weather.py — `/weather` and `/wttr` text lookup using wttr.in; image-mode variant not ported.
- [ ] __zip.py
- [ ] anime.py
- [ ] cricketscore.py
- [ ] currency_converter.py
- [ ] disasters.py
- [~] gettime.py — BKL timezone command exists; GojoRobot's external country-code lookup is not ported yet.
- [~] math.py — safe arithmetic, prime factorization, trigonometric, absolute-value and logarithm commands ported; symbolic simplify/derive/integrate/zeroes/area remain pending.
- [ ] paste.py
- [ ] ping.py
- [ ] speed_test.py
- [x] ud.py — async Urban Dictionary lookup via its public API.
- [ ] wallpaper.py
- [x] wiki.py — async Wikipedia summary lookup adapted to Pyrogram; uses the public Wikipedia API.

### Fun, media, and extras
- [ ] AmeliaSpecial.py
- [ ] Zombies.py
- [ ] __musicals.py
- [ ] __nightmode.py
- [ ] __songs.py
- [ ] fun.py
- [ ] fun_strings.py
- [ ] logomaker.py
- [ ] nightmodebtn.py
- [ ] pokedex.py
- [ ] shippering.py
- [ ] stickers.py
- [ ] truth_and_dare.py
- [ ] truth_and_dare_string.py

### Developer and maintenance tools
- [ ] _pyrogithub.py
- [ ] __core.py
- [ ] __encrypt.py
- [ ] __forcesubs.py
- [ ] __heroku.py
- [ ] __shield.py
- [ ] backups.py
- [ ] debug.py
- [ ] dev.py
- [ ] eval.py
- [ ] error_handler.py
- [ ] get_common_chats.py
- [ ] misc.py
- [ ] music.py
- [ ] remote_cmds.py
- [ ] sed.py
- [ ] shell.py

### Shared helpers and persistence
- [ ] helper_funcs/*
- [ ] helper_funcs/telethn/*
- [ ] sql/*
- [ ] sql_extended/*

## BKL baseline (already present; verify parity before replacing)
- [x] AFK
- [x] Anti-flood
- [x] Chatbot (MongoDB-backed)
- [x] Group extras
- [x] IDs
- [x] Moderation (current subset)
- [x] Notes
- [x] Ping
- [x] Speech-to-text
- [x] Start and callback menus
- [x] Stats
- [x] Utilities (current subset)
- [x] Welcome (current subset)

## Migration status

- [x] Compared the upstream and BKL package trees.
- [x] Identified the framework and persistence mismatch.
- [ ] Build a command/handler parity map for every upstream module.
- [x] First utility batch: add safe `/math` and `/calc`, `/factor`, `/sin`, `/cos`, `/tan`, `/arcsin`, `/arccos`, `/arctan`, `/abs`, and `/log` handlers; document them in Help.
- [~] Port missing features in dependency-safe batches — initial ports: Wikipedia, text weather, and Urban Dictionary; most upstream modules remain pending.
- [ ] Port required MongoDB collections and indexes.
- [ ] Rebuild inline keyboards and callback routing in Pyrogram.
- [ ] Validate every Help command against registered handlers (Wikipedia handler registered; full parity audit pending).
- [ ] Run import/compile checks and a startup smoke test.
- [ ] Mark each feature complete only after implementation and validation.

**Important:** The checklist above records scope only. Unchecked items are not
implemented yet. Some upstream integrations may need replacement APIs or may
be intentionally omitted if they are obsolete, insecure, or incompatible.

