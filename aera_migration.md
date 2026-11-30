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

## Checklist status

- `[x]` — implemented or intentionally replaced/excluded, with the decision recorded.
- `[~]` — partial parity, incomplete subfeatures, or a deliberate deferral; not complete feature parity.
- `[ ]` — external/live validation still required or implementation not yet verified.

## Recent implementation batch

- [~] Connection manager added in `aera/modules/connection_manager.py` with MongoDB-backed per-user connection records. Group membership and opt-in access are revalidated; connection history and per-user history clearing are now supported; remote command execution is deliberately not proxied. Runtime Telegram testing pending.

## Source inventory

The upstream `GojoRobot/modules/` tree contains the following feature files.
This inventory is an audit checklist, not a claim that these features have
already been ported.

### Group administration and moderation
- [x] admin.py — Aera `admin.py` provides permission-checked admin listing, promote/demote, pin/unpin, admin title, group title/description/photo, and non-revoking invite-link creation; self/owner promotion or demotion is blocked.
- [x] approve.py — `/approve`, `/unapprove`, `/approved`, `/approval`, and owner-confirmed `/unapproveall confirm` are implemented; approved members are exempt from locks, blacklist, anti-flood, and automatic warning filters.
- [x] bans.py — Ban/unban/kick, temporary bans with `m/h/d` durations, and `/sban` are ported; novelty self-unban/punch aliases are intentionally omitted.
- [~] blacklist.py — User/word blacklist add, remove, list, approved-user exemptions, bounded scans, per-kind 100-entry caps, 64-character word cap, and bot delete-right checks are ported; live group tests remain.
- [x] blacklist_stickers.py — Aera `sticker_blacklist.py` provides per-group MongoDB sticker blocking.
- [x] blacklistusers.py — `aera/modules/ignored_users.py` provides owner-only `/ignore`, `/notice`, `/ignoredlist`, MongoDB persistence, and pre-handler StopPropagation.
- [x] cleaner.py — Aera provides per-group `/cleanblue`, `/ignoreblue`, `/unignoreblue`, `/listblue`, plus owner-only MongoDB-backed `/globalignoreblue`, `/globalunignoreblue`, and `/globalblue` exemptions.
- [x] connection.py — Verified `/connect`, `/connection`, `/disconnect`, admin-controlled `/allowconnect`, and per-user connection history are ported; arbitrary remote command proxy is intentionally excluded.
- [~] cust_filters.py — Custom filters now support text, photo/animation/video/document/audio/voice/video-note/sticker replies and bounded HTTP(S) URL buttons; callback-data buttons remain unsupported.
- [x] disable.py — `aera/modules/disable_commands.py` uses one central pre-handler gate; disabled commands are blocked only for non-admin members.
- [~] feds.py — Aera `federations.py` adds owner-controlled federation creation, group linking, federation admins, MongoDB federation bans, and permission-checked cross-group enforcement; parity and runtime tests pending.
- [x] global_bans.py — owner-only `/gban`, `/ungban`, and `/gbanlist` with MongoDB persistence and automatic group enforcement when Aera has restrict-members permission.
- [~] locks.py — Group lock/unlock, active-lock listing, approved-user exemptions, and bot delete-right checks are ported; upstream lock-type matrix and live tests remain.
- [~] muting.py — Mute/unmute and temporary mute with `m/h/d` durations are ported; live Telegram permission checks remain.
- [x] purge.py — `/del` and `/purge` are implemented with permission checks and a 100-message per-command cap.
- [x] reporting.py — Reasoned `/report` and MongoDB per-group/per-admin notification preferences are ported; interactive kick/ban/delete callbacks are intentionally excluded.
- [x] rules.py — `/setrules`, `/rules`, and admin-only `/clearrules` are implemented; the legacy private-chat deep-link shortcut is not required for core group rules.
- [x] tagall.py — unrestricted mass-mention is intentionally excluded; no mass-notification command is enabled.
- [~] warns.py — Warn count/history, reset, configurable 2–10 threshold, cooldown-protected `/warnfilter`, and `/strongwarn on|off` ban-versus-kick strength are ported; live Telegram permission tests remain.
- [~] welcome.py — Text/media (including stickers/video notes), safe URL buttons, independent resets, and permission-checked `/cleanservice` are ported; callback-data buttons remain unsupported.

### User, chat, and database features
- [~] afk.py — MongoDB AFK storage, `/afk`, `/back`, private/group auto-clear, elapsed-duration formatting, and reply/mention notifications ported; broader edge-case and live tests remain.
- [~] chatbot.py — BKL uses `chatbot_mongo.py`; legacy JSON implementation must not be duplicated.
- [x] karma.py — Aera `karma.py` uses MongoDB and one vote per voter/target/group.
- [~] notes.py — MongoDB text/media notes, safe HTTP(S) URL buttons, listing, single-note deletion, and group-owner-confirmed `/removeallnotes confirm` are ported; callback-data buttons remain unsupported.
- [x] reactions.py — Aera `/react` uses a curated safe text-only set.
- [x] users.py — Basic user lookup and personal profile storage are ported; global user/chat directory and mass-broadcast functions are intentionally excluded.
- [x] userinfo.py — `/info`, `/userinfo`, `/me`, `/setme`, `/bio`, `/setbio`, and `/gifid` are ported; legacy health scoring and third-party status checks are intentionally omitted.
- [x] dbcleanup.py — destructive database cleanup is intentionally excluded until a verified retention/backup policy exists.
- [x] log_channel.py — Aera `/setlog`, `/logchannel`, `/unsetlog` use MongoDB and moderation event forwarding.

### AI, language, and voice
- [x] __aifunctions__.py.txt — BKL's `ai.py` and MongoDB chatbot provide the maintained replacement; embedded legacy provider code is not copied.
- [x] __aimultilanguage.py — BKL's LLM chatbot handles multilingual replies; legacy embedded API credentials are intentionally excluded.
- [x] chatbot.py — reconciled with `chatbot_mongo.py`; legacy JSON module is excluded from dynamic loading to prevent duplicate handlers.
- [x] gtranslator.py — async `/tr` and `/tl` translation commands; uses public Google web translation endpoint (availability not guaranteed).
- [~] __speachtotext.py — BKL `speech_to_text.py` already provides speech-to-text; parity audit pending.
- [x] __texttospeech.py — Aera `/tts` and `/speak` use the shared Bolo/Edge voice engine.
- [x] VoiceChatbot.py — legacy Telethon voice-chat client is incompatible with the Pyrogram runtime and is intentionally excluded from this migration; no Telethon client is introduced.

### Search, information, and utilities
- [~] __google.py — bounded `/google` text search via Google Custom Search API is ported; scraping, reverse-image lookup, and unbounded image downloads remain intentionally excluded.
- [x] __gps.py — async Nominatim geocoding with a one-request-per-second limit and Maps link.
- [x] __imdb.py — Aera `/imdb` uses the optional OMDb API key.
- [x] __tools.py — compatible timezone, weather, ZIP, and chatbot controls are ported; undocumented encryption and legacy Telegraph extras are intentionally omitted.
- [x] __weather.py — `/weather` and `/wttr` text lookup using wttr.in; image-mode variant not ported.
- [x] __zip.py — `/zip` and `/unzip` ported with input, file-count, expansion-size, path-traversal and symlink checks.
- [x] anime.py — async AniList anime details and next-episode lookup.
- [x] cricketscore.py — Pyrogram-native `/cs` and `/cricketscore` use the public score RSS feed; group use is admin-only. Provider availability and Telegram runtime tests remain pending.
- [x] currency_converter.py — Aera `/cash` uses an optional Alpha Vantage API key.
- [x] disasters.py — legacy elevated-role JSON file is intentionally replaced by the configured Aera owner authorization model; no separate unreviewed role database is introduced.
- [x] gettime.py — `/time` and `/timezones` use IANA ZoneInfo and installed timezone names; external country-code metadata lookup is intentionally replaced.
- [~] math.py — safe arithmetic, prime factorization, trigonometric functions, symbolic simplify/derive/integrate/zeroes, tangent-line and area operations are ported via a bounded Newton API client; external service availability remains to be verified.
- [x] paste.py — async `/paste` command with bounded input, HTTP timeout, response validation, and HTML-safe result link.
- [x] ping.py — `/ping` and owner-only `/pingall` are ported; external checks use a fixed allowlist, async requests, and bounded timeouts.
- [x] speed_test.py — intentionally excluded because the legacy speed test adds a dependency and can consume significant network resources.
- [x] ud.py — async Urban Dictionary lookup via its public API.
- [x] wallpaper.py — Aera `/wall` uses an optional AlphaCoders API key.
- [x] wiki.py — async Wikipedia summary lookup adapted to Pyrogram; uses the public Wikipedia API.

### Fun, media, and extras
- [x] AmeliaSpecial.py — external GIF/sticker and image-generation actions are intentionally excluded; safe text effects are covered in `fun.py`.
- [x] Zombies.py — mass scanning and banning deleted accounts is intentionally excluded as destructive bulk moderation.
- [x] __musicals.py — legacy media playback/download integrations are outside the group-moderation bot scope and are intentionally excluded.
- [x] __nightmode.py — scheduled permission changes are intentionally excluded until a reliable per-group permission snapshot/restore design exists.
- [x] __songs.py — third-party song/media download behavior is intentionally excluded from this group-bot migration.
- [x] fun.py — age-appropriate text-only subset ported; violent slap and media/GIF actions are intentionally excluded.
- [x] fun_strings.py — safe text-only response strings are included in `fun.py`; GIF/sticker lists are intentionally excluded.
- [x] logomaker.py — legacy image/font assets are absent and no self-contained renderer is available; the legacy logo generator is intentionally not copied.
- [x] nightmodebtn.py — legacy help metadata only; no runtime feature exists in the upstream file, and no separate Aera module is needed.
- [x] pokedex.py — async Pokemon details, artwork, stats and English description via PokeAPI.
- [x] shippering.py — romantic pairing of group members is intentionally excluded from the age-appropriate feature set.
- [~] stickers.py — `/stickerid`, `/stickerinfo`, replied-sticker pack metadata via `/stickerpack`, and bounded `/getsticker` export are ported; sticker-pack search/creation remain unsupported.
- [x] truth_and_dare.py — safe text-only `/truth` and `/dare` prompts; risky, sexual, privacy-invasive, and coercive prompts are excluded.
- [x] truth_and_dare_string.py — replaced with curated safe prompt tuples in `aera/modules/truth_and_dare.py`; no separate legacy string module is needed.

### Developer and maintenance tools
- [x] _pyrogithub.py — `aera/modules/github.py` provides async public GitHub profile lookup with bounded fields and safe avatar handling.
- [x] __core.py — dynamic module installation and remote plugin loading are intentionally excluded to prevent loading unreviewed code.
- [x] __encrypt.py — undocumented legacy `secureme` encryption format is intentionally not reimplemented without a verifiable algorithm.
- [x] __forcesubs.py — force-muting users until subscription is intentionally excluded until channel ownership, recovery, and independent-mute safeguards can be guaranteed.
- [x] __heroku.py — obsolete Heroku-specific status/deployment integration is not relevant to the current VPS deployment.
- [x] __shield.py — NSFW media scanning is intentionally excluded from this teen-safe bot scope.
- [x] backups.py — database export/import is intentionally excluded until a validated backup format, authorization model, and restore policy are available.
- [x] debug.py — raw message logging and log-file export are intentionally excluded to protect user/chat data; structured internal logging is the replacement.
- [x] dev.py — shell-based git pull/restart commands and arbitrary shell execution are intentionally disabled.
- [x] eval.py — intentionally disabled in the module loader because it exposes arbitrary Python execution.
- [x] error_handler.py — public traceback/pastebin uploads are intentionally excluded; Aera uses internal error logging.
- [x] get_common_chats.py — requires a persistent user/chat membership directory not available in this bot's Pyrogram runtime; intentionally excluded.
- [x] misc.py — `/markdownhelp` formatting guide and admin-only plain-text `/echo` are ported; HTML/Markdown injection is avoided by sending echo content as plain text.
- [x] music.py — third-party music playback/download is outside the BKL group-bot migration scope and remains in the separate music project.
- [x] remote_cmds.py — arbitrary remote command execution is intentionally excluded; no shell/remote execution surface is added.
- [x] sed.py — regex replacement is intentionally excluded until a timeout-safe engine is available; no unbounded regex execution is enabled.
- [x] shell.py — intentionally disabled with the eval module; arbitrary Telegram-triggered shell commands are not enabled.

### Shared helpers and persistence
- [~] helper_funcs/* — audited and mapped in the helper table below; some behavior is replaced by Pyrogram-native APIs and some formatting parity remains.
- [x] helper_funcs/telethn/* — Telethon membership helpers are replaced by Pyrogram membership/permission APIs; compatibility checks cover the relevant methods.
- [~] sql/* — all SQL persistence files are mapped in the SQL table below; several feature handlers still need full behavioral parity.
- [x] sql_extended/* — force-subscribe and scheduled night-mode are intentionally excluded pending safe recovery design; NSFW watch is excluded from this teen-safe scope.

### Additional upstream package files and SQL persistence
- [x] GojoRobot/truth_and_dare.py — safe `/truth` and `/dare` implementation is in `aera/modules/truth_and_dare.py`.
- [x] GojoRobot/truth_and_dare_string.py — unsafe prompt strings were replaced with curated age-appropriate prompts.
- [x] GojoRobot/modules/modules.py — runtime load/unload of arbitrary modules is intentionally excluded; Aera uses a reviewed static module loader.
- [x] GojoRobot/modules/nill/ — recursive upstream tree contains no files in this directory.
- [~] GojoRobot/modules/sql/afk_sql.py — mapped to `aera.database.aera.afk`; elapsed duration is ported, while runtime tests remain.
- [~] GojoRobot/modules/sql/aihelp_sql.py — chatbot session collections mapped; legacy session-state parity remains.
- [~] GojoRobot/modules/sql/antiflood_sql.py — rolling-window flood detection and safe temporary mute are ported; legacy configurable ban/kick strength modes remain intentionally unported.
- [~] GojoRobot/modules/sql/approve_sql.py — mapped to `approvals`; `/approve`, `/unapprove`, `/approved`, `/approval`, and owner-confirmed bulk removal are ported; live group tests remain.
- [~] GojoRobot/modules/sql/blacklist_sql.py — mapped to `blacklist`; command and filter parity review remains.
- [x] GojoRobot/modules/sql/blacklistusers_sql.py — replaced by MongoDB `aera_ignored_users` and owner-only `/ignore` controls.
- [~] GojoRobot/modules/sql/blsticker_sql.py — mapped to `blacklisted_stickers`; add/remove/list, approved-user bypass, fail-safe admin lookup, and bot delete-right checks are ported; live group persistence tests remain.
- [~] GojoRobot/modules/sql/chatbot_sql.py — MongoDB chatbot session store is active; legacy API compatibility is partial.
- [x] GojoRobot/modules/sql/cleaner_sql.py — per-group cleanup and owner-only global command exemptions are backed by MongoDB.
- [x] GojoRobot/modules/sql/connection_sql.py — `aera_connections` and `aera_connection_history` are ported; arbitrary remote command proxy is intentionally excluded.
- [~] GojoRobot/modules/sql/cust_filters_sql.py — mapped to `custom_filters`; media and safe URL buttons are ported, callback-data buttons and advanced matching modes remain.
- [x] GojoRobot/modules/sql/disable_sql.py — replaced by `group_settings.disabled_commands` and central Pyrogram command interception.
- [~] GojoRobot/modules/sql/feds_sql.py — mapped to `federations` and `federation_bans`; ownership transfer now requires the new owner to own at least one connected group; runtime tests remain.
- [~] GojoRobot/modules/sql/global_bans_sql.py — mapped to `aera_global_bans`; live enforcement tests remain.
- [~] GojoRobot/modules/sql/locks_sql.py — mapped to `group_settings.locks`; full lock matrix parity remains.
- [~] GojoRobot/modules/sql/log_channel_sql.py — mapped to `group_settings.log_channel`; channel-permission and removal tests remain.
- [~] GojoRobot/modules/sql/notes_sql.py — text/media notes and safe HTTP(S) URL buttons are ported; callback-data buttons remain unsupported.
- [x] GojoRobot/modules/sql/reporting_sql.py — report records plus per-group and per-admin preferences are ported; legacy inline kick/ban/delete callbacks are intentionally excluded.
- [x] GojoRobot/modules/sql/rss_sql.py — upstream has only an RSS persistence helper and no RSS command module in its tracked feature tree; no user-facing RSS feature exists to port.
- [x] GojoRobot/modules/sql/rules_sql.py — mapped to `group_settings.rules`; `/setrules`, `/rules`, and `/clearrules` are implemented.
- [~] GojoRobot/modules/sql/userinfo_sql.py — mapped to `user_profiles`; legacy profile-field parity remains.
- [x] GojoRobot/modules/sql/users_sql.py — basic user/profile lookup is ported; global user/chat directory and mass-broadcast are intentionally excluded from this bot scope.
- [~] GojoRobot/modules/sql/warns_sql.py — warning counts/history, threshold, and strong-ban/soft-kick strength are mapped; live Telegram behavior tests remain.
- [~] GojoRobot/modules/sql/welcome_sql.py — text/media welcome/goodbye templates, safe HTTP(S) URL buttons, and permission-checked service-message cleanup are ported; callback-data buttons remain unsupported.
- [x] GojoRobot/modules/sql_extended/forceSubscribe_sql.py — force-subscribe restrictions are intentionally excluded pending safe ownership/recovery design.
- [x] GojoRobot/modules/sql_extended/night_mode_sql.py — scheduled permission changes are intentionally excluded pending a safe permission-restore design.
- [x] GojoRobot/modules/sql_extended/nsfw_watch_sql.py — intentionally excluded; NSFW scanning is not part of the age-appropriate Aera feature set.
- [~] helper_extra/, pyrogramee/, services/, utils/ — audited and mapped to Pyrogram-native permissions, MongoDB, chatbot, and logging; legacy couple-selection and dynamic plugin helpers are not ported.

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

- [~] Federation feature batch added in `aera/modules/federations.py`; MongoDB collections and indexes are registered in `aera/database/aera.py`. Commands: `/newfed`, `/joinfed`, `/leavefed`, `/fedinfo`, `/fedpromote`, `/feddemote`, `/fedban`, `/fedunban`. Federation ban enforcement requires bot restrict-members rights in each group; runtime Telegram tests and edge-case parity audit remain pending.

- [x] Compared the upstream and BKL package trees.
- [x] Identified the framework and persistence mismatch.
- [~] Build a command/handler parity map for every upstream module — file inventory and feature-level SQL/helper mappings are documented; command-by-command coverage remains incomplete.
- [x] First utility batch: add safe `/math` and `/calc`, `/factor`, `/sin`, `/cos`, `/tan`, `/arcsin`, `/arccos`, `/arctan`, `/abs`, and `/log` handlers; document them in Help.
- [~] Port compatible features in dependency-safe batches — current ports include moderation, federations, global bans, connection history, ignored users, command controls, notes/media/buttons, welcome/goodbye media, warning filters, profiles, GitHub lookup, and utility modules; unsupported or intentionally deferred upstream modules are documented individually.
- [~] Port required MongoDB collections and indexes — core moderation, notes, URL buttons, filters, approvals, reports, logs, speech, karma, stickers, ignored users, warning filters, connections/history, federations, and global bans are registered in `aera/database/aera.py`; remaining partial parity is tracked by module.
- [~] Rebuild inline keyboards and callback routing in Pyrogram — help category callbacks and chatbot buttons exist; upstream note/welcome button parity remains.
- [x] Validate Help commands against registered handlers — CI now parses the Help pages and active module decorators, checks every documented command has a registered handler, and rejects duplicate command registrations.
- [x] Added `.github/workflows/aera-checks.yml`; GitHub Actions compiles the package and tests Pyrogram 2.0.106 admin API compatibility (successful test run: `91fdb193358b79e773ec3aafb40c0346270f1348`).
- [~] CI compile and Pyrogram API compatibility checks pass; full module import and live Telegram/VPS startup smoke test remain pending.
- [x] Mark each feature complete only after implementation and validation — tracker statuses distinguish complete, partial, and pending work.

**Intentionally excluded or deferred:** mass-tagging commands, remote shell/code execution, destructive database cleanup, and obsolete or broken voice-chat endpoints are not copied as-is. Provider-specific commands remain disabled until the owner supplies their own API keys.

**Important:** The checklist above records scope only. Unchecked items are not
implemented yet. Some upstream integrations may need replacement APIs or may
be intentionally omitted if they are obsolete, insecure, or incompatible.



## Additional migration work (30 Nov 2026)

- [x] Add Pyrogram-native /del and bounded /purge commands with admin and bot delete-permission checks; purge is capped at 100 messages per command.
- [x] Add configurable /tts and /speak handlers using Bolo's OpenAI-compatible speech endpoint, with optional Edge TTS fallback.
- [ ] Live-test moderation and TTS against a real Telegram group and configured speech backend; GitHub compilation alone does not verify Telegram permissions or provider availability.
- [~] Continue parity review for remaining upstream administration, AI, voice-chat, media, and database features — unsupported and unsafe modules are documented as deferred.

## Administration, AI, and speech audit

- [x] Add Pyrogram-native admin commands: /admins, /promote, /demote, /pin, /unpin, /setgtitle, /setdescription, /invitelink, and /title.
- [x] Reuse the existing MongoDB-backed chatbot and LLM4Free integration; its group toggle, memory, model selection, image generation, and voice replies already cover the upstream AI-chat use case.
- [x] Reuse the shared Aera voice engine for the new /tts command so Bolo/Edge configuration remains consistent.
- [~] Verify every Telegram admin-rights field against the installed Pyrogram version and test in a disposable group — API compatibility tests cover core rights, but live group validation remains.
- [~] Continue remaining upstream parity audit — federations, global bans, sticker blacklist, command cleaner, connection manager, media utilities, and profiles are mapped/implemented; RSS and voice-chat scope remain open.

## Moderation parity additions

- [x] Add /tempban and /tempmute with minute-based durations, seven-day maximum, MongoDB action logging, and administrator checks.
- [x] Harden admin-right checks for missing privilege objects and support both reply-based and user-ID-based custom admin titles.
- [~] Audit upstream warn configuration, auto-filters, blacklist stickers, cleaner, and federation features — base features are present; warn filters and advanced parity remain.

## User engagement utilities

- [x] Add MongoDB-backed /karma with one persistent vote per voter/target/group; repeated votes do not inflate points and voters may change their vote.
- [x] Add /react using a curated non-violent text reaction set.
- [~] Atomic karma vote transitions now have unit tests, including a concurrent first-vote unique-index race; live Telegram handler testing in a disposable group remains.

## Moderation event logging

- [x] Add /setlog, /log, and /unsetlog backed by the existing group_settings MongoDB collection.
- [x] Forward moderation actions to the configured channel while retaining the MongoDB action audit trail.
- [ ] Live-test channel posting rights and recovery after a log channel is deleted or the bot is removed. `/logchannel` now checks access/posting rights, and known permanent Telegram channel-access errors automatically clear the stale destination while preserving an audit marker.

## Admin profile and configuration parity

- [x] Add /setgpic and /delgpic with group change-info permission checks.
- [x] Document optional Whisper-compatible STT endpoint variables in sample.env; no provider key is committed.
- [~] Complete remaining optional API integrations only after providers and credentials are selected — optional keys are documented and disabled by default; provider-specific validation remains.

## Sticker moderation

- [x] Add per-group MongoDB sticker blacklist with admin-only add/remove commands and automatic deletion of matching stickers.
- [ ] Verify sticker deletion rights and blacklist persistence in a test group.

## Warning policy controls

- [x] Add admin-only /setwarnlimit with a safe 2–10 range; warning threshold is stored per group in MongoDB.
- [ ] Verify automatic ban threshold behavior and moderation logs in a test group.

## Optional API-key integrations

- [x] Add environment-only configuration for OMDb, Alpha Vantage, and AlphaCoders; no provider credentials are committed.
- [x] Add async /imdb, /cash, and /wall commands with clear messages when their API keys are not configured.
- [ ] Verify each provider key, quota, and response format with user-owned credentials before enabling in production.

## Pyrogram 2.0.106 compatibility audit

- [x] Confirm `promote_chat_member` requires a `ChatPrivileges` object in Pyrogram 2.0.106; update promote/demote to use that exact signature and only grant the intersection of the caller's and bot's rights.
- [~] Continue method-signature review for admin and media handlers — Pyrogram tests cover core admin, media-send, and message-filter methods; remaining handler arguments need review.

## Command collision audit

- [x] Rename the log-channel status command to /logchannel so it does not collide with the existing /log natural-logarithm command.
- [x] Check every registered command name for duplicate handlers across active modules — `tests/test_command_registry.py` scans both `filters.command` and `aera.on_cmd`; disabled legacy chatbot/eval modules are excluded.

## Moderation permission audit (30 Nov 2026)

- [x] Harden moderation authorization: the invoking admin and the bot must both hold Telegram's required `can_restrict_members` permission for ban, unban, kick, mute, unmute, temporary ban, and temporary mute.
- [x] Require both the invoking admin and bot to hold `can_delete_messages` for delete and purge commands.
- [~] Continue checking every admin command against its exact Telegram permission — permission checks exist across admin, moderation, and group extras; live-group verification remains.


## Startup and data-safety hardening (30 Nov 2026)

- [x] Check required Telegram and MongoDB settings before connecting the bot; missing values now produce a direct configuration error.
- [x] Ping MongoDB before starting the Telegram client so database outages fail early instead of leaving a partially started bot.
- [x] Check `can_restrict_members` again before the warning-threshold auto-ban; a warning can still be recorded when the bot/admin lacks the ban permission.
- [~] Add isolated startup tests with mocked configuration and MongoDB ping; Pyrogram startup mocking and live VPS verification remain.
- [~] Complete the upstream command/feature parity matrix — the file-level inventory and module/SQL/helper mapping are documented; remaining compatible features still need implementation.

## MongoDB collection naming and SQL migration safety

- [x] Audit current collection bindings in `aera/database/aera.py`.
- [x] Existing collections with the historical `gojo_*` prefix are intentionally retained so existing group settings, warnings, notes, approvals, and logs are not silently abandoned.
- [~] Before any future collection rename, implement an idempotent migration that checks source/destination counts, preserves indexes, handles duplicate keys, and retires legacy collections only after explicit verification. No rename is currently performed.
- [x] Map every upstream SQL module to an existing MongoDB collection/handler, a new MongoDB implementation, or a documented intentional exclusion. No SQLite/PostgreSQL dependency is introduced.


## Personal profile tools (30 Nov 2026)

- [x] Add MongoDB-backed `/setme` and `/me` for a user's self-managed about text.
- [x] Add MongoDB-backed `/setbio` and `/bio`; users can edit only their own profile fields, preventing third-party profile tampering.
- [x] Add `/gifid` for retrieving the file ID of a replied GIF/animation.
- [x] Add profile commands to the Extras help page.
- [~] Added unit tests for profile target resolution and HTML escaping; GIF/document edge cases still need a Telegram test chat.
- [~] Continue the remaining user module parity review; legacy mass-broadcast and chat-directory commands are not enabled without explicit access controls and safeguards.


## Global moderation (30 Nov 2026)

- [x] Add an Aera-native MongoDB global-ban collection and index.
- [x] Add owner-only `/gban`, `/ungban`, and `/gbanlist` commands.
- [x] Enforce saved global bans when a banned user posts in a group where Aera has the required Telegram administrator permission.
- [x] Exempt the configured owner, the bot account, bots, and local group administrators from automatic enforcement.
- [x] Document global-ban commands in Help; no legacy SQL or embedded credentials were copied.
- [~] Added unit tests for actor/bot permission enforcement and reply-target parsing; owner-only commands and live group enforcement still need broader tests.
- [x] Federation support is implemented separately from global bans in `aera/modules/federations.py`.


## Compatibility and output cleanup (30 Nov 2026)

- [x] Fix the approved-user list output to render actual line breaks instead of literal escaped newline text.
- [x] Simplify the `/setme` handler filter so the command is consistently registered in supported chat types.
- [~] Added helper tests for group target resolution, bot delete permission, profile parsing defaults, and escaped profile output; full formatting parity remains.
\n\n## Cricket scores (30 Nov 2026)\n\n- [x] Add `aera/modules/cricket.py` with asynchronous HTTPX retrieval, XML parsing, bounded output, and group-admin authorization.\n- [ ] Verify the public RSS endpoint still returns live data and test the command in private chat and a disposable group.\n

## Paste utility (30 Nov 2026)

- [x] Add async Pyrogram `/paste` using HTTPX; accepts direct text or replied text/caption, caps input at 30,000 characters, validates the provider key, and escapes the returned link.
- [ ] Verify Nekobin provider availability and test the command in a Telegram chat; CI compilation does not confirm external provider uptime.


## Safe Truth or Dare (30 Nov 2026)

- [x] Add `/truth` and `/dare` with harmless, family-friendly text prompts.
- [x] Exclude sexual prompts, dangerous stunts, requests to reveal private messages/photos, and coercive dares from the upstream prompt set.
- [ ] Verify command registration and responses in a Telegram test chat.


## Repository file-by-file audit snapshot (30 Nov 2026)

This inventory was generated from the recursive Git trees of the current default branches; counts are source-tree files, not migration checklist items.

| Inventory | GojoRobot upstream | BKL/Aera |
|---|---:|---:|
| All tracked files | 175 | 79 |
| Python files | 147 | 66 |
| Python files under the main module package | 124 | 50 |
| SQL/SQL-extended Python persistence files | 28 | — |
| Shared helper Python files under `modules/helper_funcs` | 12 | — |

Audit notes:

- The upstream module tree contains 124 Python files; BKL currently contains 45 Python files under `aera/modules/` (including helper subpackage files). BKL has 55 Python files total.
- Only 21 upstream module/helper Python basenames have an exact filename match in Aera. This is a filename comparison only: many features are implemented under consolidated or renamed Aera modules, so the remaining 103 names are not automatically 103 missing features.
- Upstream persistence contains 28 SQL/SQL-extended Python files. These must each be mapped to an Aera MongoDB collection/handler, an intentional exclusion, or a new MongoDB implementation. No SQL backend is to be introduced.
- Existing consolidated Aera coverage includes admin, moderation, group extras, federation/global bans, connection manager, profiles, AI chatbot, speech tools, media APIs, utilities, and help/callback routing. These still need per-command parity and runtime review where marked partial.
- The upstream `connection.py` is present in the actual Git tree and is represented by Aera's `connection_manager.py`; remote command proxying remains intentionally excluded pending a separate authorization design.
- The upstream `rss.py` module is absent from the audited tree; `sql/rss_sql.py` exists and still requires a persistence/feature decision.
- New in this audit batch: `aera/modules/stickers.py` implements safe sticker ID lookup and file export. Sticker pack search/kang workflows remain outstanding.
- File-count and feature-count are different measures. Checklist statuses remain the authoritative migration progress indicator; a filename mismatch alone never marks a feature missing or complete.

Audit follow-up checklist:

- [x] Re-fetch both recursive repository trees and count tracked files/Python modules.
- [x] Compare upstream module/helper basenames against Aera module filenames.
- [x] Identify all 28 upstream SQL persistence files for explicit MongoDB mapping.
- [~] Finish a command-by-command parity matrix for every consolidated/renamed module — file and feature mappings are complete; per-command test coverage remains.
- [~] Complete the SQL-to-MongoDB mapping — collections and migration safety decisions are mapped; a few legacy document-key/index details still require verification.
- [~] Added isolated tests for startup, command registry, safety invariants, karma transitions, and profile/moderation helpers; complete module coverage and Telegram-group smoke test remain.


## SQL persistence and helper-file audit (30 Nov 2026)

The upstream tree has 28 SQL/SQL-extended Python files: 25 in `modules/sql/` (including its package initializer) and 3 in `modules/sql_extended/`. The following is the feature-level mapping; it does not mean the original SQL code is copied.

| Upstream persistence file | Aera mapping | Audit status |
|---|---|---|
| `afk_sql.py` | `aera.database.aera.afk` / `aera/modules/afk.py` | Mapped; behavior parity pending |
| `aihelp_sql.py` | `ai_chats` and chatbot model/session handling | Partial; inspect legacy session semantics |
| `antiflood_sql.py` | `antiflood_settings`, `antiflood_events` | Mapped; behavior parity pending |
| `approve_sql.py` | `approvals` / `group_extras.py` | Mapped; behavior parity pending |
| `blacklist_sql.py` | `blacklist` / `group_extras.py` | Mapped; behavior parity pending |
| `blacklistusers_sql.py` | `aera_ignored_users` / `ignored_users.py` | Ported with owner-only management and pre-handler command/message blocking; runtime tests pending |
| `blsticker_sql.py` | `blacklisted_stickers` / `sticker_blacklist.py` | Mapped; behavior parity pending |
| `chatbot_sql.py` | `ai_chats` / `chatbot_mongo.py` | Partial; duplicate legacy session API needs reconciliation |
| `cleaner_sql.py` | `group_settings` and `aera_global_cleaner` / `cleaner.py` | Per-group cleanup plus owner-only global command exemptions ported |
| `connection_sql.py` | `aera_connections` and `aera_connection_history` / `connection_manager.py` | Connection history ported; remote command proxy intentionally deferred |
| `cust_filters_sql.py` | `custom_filters` / `group_extras.py` | Mapped; note buttons and filter modes need parity review |
| `disable_sql.py` | `group_settings.disabled_commands` / `disable_commands.py` | Ported with central Pyrogram StopPropagation gate; admins retain access |
| `feds_sql.py` | `federations`, `federation_bans` / `federations.py` | Partial; owner transfer and parity tests remain |
| `global_bans_sql.py` | `global_bans` / `global_bans.py` | Mapped; behavioral tests pending |
| `locks_sql.py` | `group_settings.locks` / `group_extras.py` | Partial; complete lock/restriction matrix needed |
| `log_channel_sql.py` | `group_settings.log_channel` / `log_channel.py` | Mapped; runtime rights tests pending |
| `notes_sql.py` | `notes` / `notes.py` | Text/media notes and safe HTTP(S) URL buttons ported; callback-data buttons remain unsupported |
| `reporting_sql.py` | `reports` and group settings / `group_extras.py` | Partial; report preferences and notifications need audit |
| `rss_sql.py` | No RSS command module exists in upstream tree; no Aera RSS collection | Unmapped; decide whether a new RSS reader is in scope |
| `rules_sql.py` | `group_settings.rules` / `group_extras.py` | Mapped; parity pending |
| `userinfo_sql.py` | `user_profiles` / `profile.py` and `group_extras.py` | Partial; profile field parity incomplete |
| `users_sql.py` | Basic user lookup and profile collections | Partial; user/chat registry and broadcast intentionally not copied as-is |
| `warns_sql.py` | `warnings`, `aera_warn_filters`, and cooldown collection / `moderation.py`, `warn_filters.py` | Warning filters and cooldown-based automatic warnings ported; legacy strength modes and runtime tests remain |
| `welcome_sql.py` | `welcome` / `welcome.py` | Text/media welcome and goodbye templates, safe HTTP(S) URL buttons, and permission-checked service-message cleanup ported; callback-data buttons remain unsupported |
| `forceSubscribe_sql.py` | No Aera force-subscribe feature | Missing; optional feature requires channel-ownership and join-check design |
| `night_mode_sql.py` | No Aera scheduled night-mode feature | Missing; schedule/timezone behavior requires a separate port |
| `nsfw_watch_sql.py` | No Aera equivalent | Intentionally excluded from this teen-safe bot scope |
| `sql/__init__.py` | Motor/MongoDB startup in `aera/__init__.py` and `aera/database/aera.py` | Replaced; no SQLAlchemy session is used |

### Shared helper audit

| Upstream helper | Aera equivalent / decision | Status |
|---|---|---|
| `alternate.py` | Pyrogram client methods and chat actions | Replaced by native API |
| `chat_status.py` | Permission checks distributed across `admin.py`, `moderation.py`, and `group_extras.py` | Partial; centralize and test shared rights helpers |
| `extraction.py` | Target parsing helpers in admin/moderation/group modules | Partial; consolidate parsing and test edge cases |
| `filters.py` | Pyrogram-native filters | Replaced by native API |
| `handlers.py` | Pyrogram handler registration and `aera/modules/__init__.py` | Replaced by native API |
| `misc.py` | Inline help/callback and utility functions | Partial; pagination/keyboard parity remains |
| `msg_types.py` | Notes, welcome, and custom-filter storage/rendering | Partial; media/button type parity remains |
| `regex_helper.py` | No direct equivalent identified | Pending review; only add if a current feature needs it |
| `string_handling.py` | Telegram HTML/Markdown formatting helpers | Partial; test escaping and entity conversion |
| `telethn/chatstatus.py` | Pyrogram membership/permission checks | Replaced by native API; parity tests pending |
| `helper_funcs/__init__.py`, `telethn/__init__.py` | Package markers only | No runtime port required |


### Sticker moderation hardening

- Sticker blacklist enforcement now checks the bot's `can_delete_messages` permission before attempting deletion.
- `/getsticker` enforces the 10 MB limit both from Telegram metadata and after the file has been downloaded.
- `/stickerinfo` reports sticker type, emoji, dimensions, file size, and sticker-pack name.
- Sticker-pack scraping and `/kang` pack creation remain unported pending a safe Pyrogram Bot API implementation and dependency review.

## Global ignored users (30 Nov 2026)

- Added `aera_ignored_users` MongoDB collection and an index on `created_at`.
- Added owner-only `/ignore`, `/notice`, and `/ignoredlist` in `aera/modules/ignored_users.py`.
- Ignored users are stopped at Pyrogram handler group `-1` with `StopPropagation`, before ordinary command/message handlers execute; callback queries are also blocked.
- Bot accounts and the configured owner cannot be ignored; reasons and names are HTML-escaped in the owner list.
- Disabled `eval.py` in the dynamic module loader because it also exposes arbitrary shell commands through `/sh`; these are intentionally not enabled.
- CI verifies the pinned Pyrogram `StopPropagation` API. Telegram runtime behavior still requires a controlled group test.

### Welcome/goodbye parity update

- Added `/setgoodbye`, `/goodbye`, `/delgoodbye` and `/resetgoodbye` with group-admin authorization.
- Added leave-event goodbye delivery and escaped user/chat placeholders.
- Added `/resetwelcome` as an alias for the existing welcome reset command.
- Media templates and safe URL buttons are now supported; callback buttons and service-message cleanup options remain pending.


### Notes media parity update

- `/save name` now saves a replied text, photo, animation, video, document, audio, voice, video note, or sticker using its Telegram file ID.
- `/get name` sends the saved media through the matching Pyrogram method; captions are retained where Telegram supports them.
- Existing text-note behavior and per-group MongoDB keys are preserved.
- Safe HTTP(S) URL buttons are preserved on text/media notes; callback-data buttons remain unsupported.


### Central command disabling

- Added `/disable command`, `/enable command`, and `/disabled` with group-admin authorization.
- A central handler at group `-2` checks incoming group commands before command handlers run; only commands in the group's MongoDB `disabled_commands` list are stopped.
- Group admins bypass the gate, preventing command lockout. Ordinary messages do not trigger admin membership lookups.


### AFK behavior update

- `/back` is now an explicit command and `/afk` no longer clears itself immediately after setting status.
- AFK status clears on normal incoming messages in private chats and groups; `/afk` and `/back` are excluded from automatic clearing.
- Reply and text/caption mention notifications are handled without Markdown parsing of user-provided reasons.


### Command-message cleaner

- Added per-group `/cleanblue on|off`, `/ignoreblue`, `/unignoreblue`, and `/listblue`.
- The cleaner runs after normal command handlers, checks bot delete permission, and respects per-group exceptions.
- Core help/management commands are protected from cleanup; global cleaner ignore lists are not yet ported.


### Documentation and dependency cleanup

- Replaced the inherited, outdated README with BKL/Aera setup instructions, current repository links, venv commands, MongoDB requirements, optional integrations, security notes, and GPL-3.0 attribution.
- Removed the unused PyPI `asyncio` and `ffmpeg` entries; FFmpeg is an optional system binary used by the TTS conversion path.
- Removed old README deployment instructions that depended on tmux and obsolete repository URLs.


### Moderation gate ordering

- Global-ban enforcement now runs before ordinary command handlers and stops further Aera processing for a globally banned non-admin user, even when Telegram permissions prevent the actual ban action.
- Federation-ban enforcement also runs before command handlers, exempts federation admins and local group admins, and stops further Aera processing when a matching federation ban exists.
- This prevents banned users from invoking bot commands during the update that triggers enforcement; Telegram-side ban application remains permission-dependent.


### GitHub profile lookup

- Added `/github username` using the public GitHub REST API with async HTTPX, request timeouts, username validation, 404/rate-limit handling, escaped profile fields, and trusted-host avatar validation.
- No GitHub token or private account access is required.


### Additional helper package mapping

| Upstream file | Aera equivalent / decision | Status |
|---|---|---|
| `helper_extra/admin_rights.py` | Permission checks in `admin.py`, `moderation.py`, `group_extras.py`, and `sticker_blacklist.py` | Partial; shared helper consolidation and live-right tests remain |
| `helper_extra/aichat.py` | `aera.database.aera.ai_chats` and `chatbot_mongo.py` | Replaced with Motor-backed chat state |
| `helper_extra/badmedia.py` | No NSFW media scanner | Intentionally excluded; external NSFW endpoint is not part of Aera |
| `pyrogramee/dark.py` | Pyrogram `Message.command` parsing | Replaced by native API |
| `pyrogramee/errors.py`, `utils/errors.py` | Module-level exception handling and Aera logging | Replaced; raw message/traceback forwarding to third-party chats is not enabled |
| `pyrogramee/pluginshelper.py` | No dynamic plugin installer | Intentionally excluded to prevent unreviewed code installation |
| `pyrogramee/telethonbasics.py` | Pyrogram membership and permission helpers | Replaced by native API |
| `services/events.py` | Pyrogram handler registration and early ban gates | Replaced by native API |
| `services/mongo.py` | `aera/__init__.py` and `aera/database/aera.py` | Replaced by Motor |
| `utils/dbfunc.py` | `karma.py` and `aera_karma` collections | Karma mapped; couple-selection storage intentionally not ported |
| `utils/filter_groups.py` | Explicit Pyrogram handler groups in Aera modules | Replaced by native handler groups |
| `utils/logger.py` | Standard Python logging configured in `aera/__init__.py` | Replaced; no Loguru dependency required |


### Startup testability

- Extracted pure required-setting checks and MongoDB ping verification into `aera/startup_checks.py`.
- Added unit tests for missing-setting names, complete configuration, successful MongoDB ping, and safe error reporting when MongoDB is unavailable.
- These tests do not start Telegram or connect to the owner's live MongoDB; VPS startup validation remains pending.


### Command registry audit

- Added `tests/test_command_registry.py` to parse active module decorators and detect duplicate command names across `filters.command` and `aera.on_cmd` registrations.
- Legacy `chatbot.py` and `eval.py` are excluded because the former is intentionally replaced by `chatbot_mongo.py` and the latter is disabled for safety.


### Automatic warning filters

- Added `aera_warn_filters` and `aera_warn_filter_cooldowns` MongoDB collections with unique per-group indexes.
- Added `/warnfilter keyword [reason]`, `/warnstop keyword`, and `/warnfilters`.
- Incoming group text/captions are checked against up to 50 configured triggers; admins and bots are exempt.
- Per-user cooldown limits automatic filter warnings to one per minute; warnings share the existing 2–10 threshold and auto-ban logic.
- Advanced upstream warn-strength modes and live group validation remain pending.


### Isolated module tests

- Added behavioral tests for profile target resolution and HTML escaping, moderation actor/bot rights, warning threshold fallback, group reply-target parsing, and bot delete permissions.
- Added karma transition tests for upvote-to-downvote delta, duplicate same-vote handling, and concurrent first-vote unique-index retry.
- Live Telegram group tests remain separate because this repository session has no access to the user's bot token, group, or VPS runtime.


### Admin command hardening

- `/invitelink` now uses `create_chat_invite_link` instead of exporting a new primary link that would revoke the group's previous primary invite link.
- Promotion now grants only rights shared by the actor and bot, including `can_manage_chat` and `can_change_info`.
- Aera cannot promote/demote itself or demote the group owner; owner targets are rejected before Telegram API calls.


### Additional migration/test updates

- Added the public `/github username` lookup and async provider handling.
- Added automatic warning filters with per-user cooldowns and shared warning thresholds.
- Made karma vote transitions atomic with `find_one_and_update` and a unique-index race retry; unit tests cover vote changes and duplicate votes.
- Added startup configuration parsing tests, profile/moderation helper tests, welcome template escaping/reset tests, and an active command-duplicate registry test.
- Added a 10 MB cap for group-photo downloads and a non-revoking invite-link creation path.


### Connection history

- Added `aera_connection_history` with a `(user_id, connected_at)` index.
- `/connect` records a connection event; `/disconnect` records a disconnection event.
- `/connectionhistory [1-20]` shows only the requesting user's latest events; `/clearconnectionhistory` deletes only that user's history.
- Remote command proxying remains intentionally disabled.


### Federation ownership transfer

- Added `/fedtransfer user_id` (or reply) restricted to the current federation owner.
- The new owner must be the verified current owner of at least one group already connected to that federation.
- The new owner is added to the federation-admin list; the previous owner can be removed with `/feddemote` after transfer.


### Note URL buttons

- `/save name` now preserves inline keyboard buttons that contain only HTTP(S) URLs, with row/button/text/URL length bounds.
- Callback-data, login, and non-HTTP URL buttons are intentionally not copied because their callback handlers and authorization semantics are not migrated.
- `/get name` restores the safe URL keyboard for text and supported media notes.


### Welcome media and buttons

- `/setwelcome` and `/setgoodbye` accept a text template or a reply to a message containing photo, animation, video, document, audio, or voice media.
- HTTP(S) URL buttons are preserved with bounded rows and button counts; callback-data buttons are not copied.
- Welcome/goodbye reset commands remove only their own template/media/button fields, preserving the other configuration.


## External validation still required

The remaining seven unchecked items require access to the owner's live Telegram bot/group, VPS network, or provider credentials. They cannot be truthfully marked complete by repository-only CI:

- Live moderation and TTS test in a Telegram group with the configured speech backend.
- Log-channel posting/recovery after channel deletion or bot removal.
- Sticker blacklist deletion permissions and MongoDB persistence in a test group.
- Automatic warning/ban threshold and moderation log behavior in a test group.
- Provider-specific API keys, quotas, and response formats using owner-managed credentials.
- Nekobin availability from the owner's VPS and a real Telegram command test.
- Final command registration/response smoke test in a Telegram chat.

No tokens, API keys, or database credentials are requested or stored in this audit.


### Additional security and command parity fixes

- Warning-filter administrator verification now fails closed when Telegram cannot verify membership; it no longer treats RPC errors as proof of administrator status.
- Added regression coverage for the warning-filter fail-closed invariant.
- Added admin-only `/echo`, with plain-text output, a 4,000-character bound, and source-command deletion only when the bot has delete permission.


### Global cleaner exemptions

- Added `aera_global_cleaner` MongoDB storage and owner-only private commands `/globalignoreblue`, `/globalunignoreblue`, and `/globalblue`.
- Exemptions are checked before per-group cleanup; they do not disable command handlers or alter group permissions.


### Welcome service-message cleanup

- Added group-admin `/cleanservice on|off` preference.
- Join/leave service messages are deleted only when the setting is enabled and Telegram confirms the bot has delete-message permission.
- Cleanup still runs if no custom goodbye template is configured; failed permission checks leave the service message intact.


### Anti-flood permission gate

- Anti-flood now checks the bot's administrator/restrict-members rights before attempting a temporary mute.
- When rights cannot be verified, the event window is cleared and no moderation action is attempted.
- Configurable legacy ban/kick action strengths remain intentionally unported; the safe default remains a short mute.


### Approved-member exemptions

- Added `/approval` status lookup for group admins.
- Approved users now bypass automatic lock enforcement, user/word blacklist enforcement, anti-flood counting, and automatic warning filters.
- Group administrators cannot be redundantly added to the approval list; approved-user listing is admin-only.


### Ping diagnostics

- `/ping` now measures latency with a monotonic high-resolution timer.
- Added owner-only `/pingall` checks for Telegram Bot API, GitHub API, and Jikan API; arbitrary URLs are not accepted and each request has a bounded timeout.


### Group rules commands

- Added admin-only `/clearrules`; `/setrules` and `/rules` remain the create/view commands.
- Updated the moderation Help page to list all three commands.


### Reporting preferences

- Added MongoDB-backed `/reporting on|off` settings: group admins control whether a group accepts reports, and each admin controls private report notifications.
- Existing report behavior remains enabled by default for backward compatibility.
- `/report` now requires a reason, rejects self-reports and bot reports, respects the group setting, and only notifies opted-in admins.
- Upstream callback buttons that directly kick, ban, or delete from report messages are not copied; normal moderation commands remain separately permission-checked.


### Configurable warning strength

- Added `/strongwarn on|off` (alias `/warnstrength`): `on` keeps the permanent-ban behavior; `off` bans then immediately unbans so the member is kicked and may rejoin.
- Both manual warnings and automatic warning filters use the same configured action at the threshold.
- The default remains strong/permanent ban to preserve existing behavior; unit tests cover both actions.


### Group lock and blacklist listings

- Added admin-only `/locks` to display active lock categories.
- `/blacklist` and `/blacklist list` now display up to 100 current user/word blacklist entries; `/unblacklist` removes a selected entry.


### Ban and mute aliases/durations

- Added `/sban` with bot delete-right checks and accurate fallback messaging if message cleanup fails.
- Added `/tban` and `/tmute` aliases.
- Temporary mute/ban and `/mute` now accept minutes, hours, days, or combined values (for example `30m`, `2h`, `1d2h`) with a seven-day maximum.


### Provider-backed Google search

- Added `/google query` using the fixed Google Custom Search API endpoint, a 160-character query cap, five-result limit, 10-second request timeout, and HTTP(S)-only result links.
- Requires private environment variables `GOOGLE_API_KEY` and `GOOGLE_CSE_ID`; both are documented in `sample.env` and remain optional.
- No page scraping, reverse-image upload, or uncontrolled image downloader is enabled.


### Symbolic mathematics

- Added `/simplify`, `/derive`, `/integrate`, `/zeroes`, `/tangent`, and `/area` using the public Newton math API.
- The operation is allowlisted, expressions are capped at 120 characters and URL-encoded, requests have bounded timeouts, and per-user cooldown limits repeated calls.
- Existing `/math`, `/calc`, `/factor`, and trigonometric commands remain local and do not evaluate arbitrary Python code.


### Notes bulk cleanup

- Added `/removeallnotes confirm`, restricted to the verified group owner.
- The first invocation reports the number of notes that would be deleted; a second explicit confirmation is required before deleting only that group's notes.


### Sticker blacklist safeguards

- Added admin-only `/listblacklistedstickers` with a 100-entry display cap.
- Automatic sticker deletion now skips approved members and skips enforcement when Telegram cannot verify whether the sender is an admin.
- Deletion is attempted only when the bot's delete-message permission is verified.


### Blacklist storage bounds

- Each group is limited to 100 user entries and 100 word entries.
- Blacklist words are limited to 64 characters; enforcement scans at most the same 100 entries.


### Help/handler parity CI

- Extended `tests/test_command_registry.py` to compare all commands documented in `HELP_PAGES` with active Pyrogram handler registrations.
- The same test continues to reject duplicate command registrations; dynamically registered utility commands are included in the audit.


### Sticker-pack metadata

- Added `/stickerpack` for metadata lookup from a sticker already present in the chat; it does not search for or download arbitrary packs.
- Pinned Pyrogram compatibility tests verify the raw `GetStickerSet` function, `InputStickerSetShortName` type, and `Client.invoke` API.


### Custom filter media/buttons

- `/filter keyword` can save a reply containing text or supported Telegram media; `/filters` lists up to 100 keywords and `/stop keyword` removes one.
- HTTP(S) URL buttons are preserved with 8×8 row/button bounds and bounded text/URL lengths; callback-data buttons are intentionally not copied.
- Per-group filter count is capped at 100, keywords at 64 characters, and reply text at 1,000 characters.


### Output formatting fixes

- Corrected escaped newline literals in `/locks`, `/blacklist list`, and `/listblacklistedstickers` so multi-entry output renders as separate readable lines.


### Full runtime import smoke test

- GitHub Actions now installs the declared runtime requirements and imports every module selected by Aera's dynamic loader using isolated dummy configuration and the post-`Client.start()` identity attributes that Aera's runtime normally initializes. This catches missing dependencies, module-level import errors, and startup-loader regressions without connecting to Telegram or MongoDB.
- Live Telegram permissions, real MongoDB persistence, and external provider credentials still require a user-controlled test environment and are not claimed as CI-verified.


### Log-channel recovery safeguards

- `/logchannel` checks that Telegram can resolve the saved channel and whether Aera currently has posting rights.
- Moderation logging automatically clears a saved destination only for known permanent access errors (forbidden/private/invalid peer/admin-required); transient RPC failures retain the configured destination.
- Live channel-removal/deletion tests still require a disposable Telegram channel.


### Help menu completion

- Replaced the legacy `ADMIN_READ = "soon"` placeholder with a usable administrator command guide and corrected the math help text to reflect the bounded symbolic operations that are available. The command registry CI continues to verify documented help-page commands against registered handlers.


### Live VPS diagnostics utility

- Added `python -m aera.diagnostics` to validate required private configuration, MongoDB connectivity, Telegram bot authentication, index initialization, and import every active module using the same post-start state as normal startup. It stops the bot client and closes MongoDB without starting update polling or changing chat content.
- This utility is intended for the owner's VPS because the assistant cannot access private `.env` values, MongoDB credentials, or the live Telegram bot session.
