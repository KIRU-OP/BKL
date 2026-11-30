"""Repository-level safety invariants for the Aera migration.

These checks complement Pyrogram API tests; they do not replace live Telegram
or MongoDB integration tests.
"""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read_source(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


class AeraSafetyInvariantTests(unittest.TestCase):
    def test_enforcement_gates_run_before_regular_handlers(self):
        expected = {
            "aera/modules/global_bans.py": -4,
            "aera/modules/federations.py": -3,
            "aera/modules/disable_commands.py": -2,
            "aera/modules/ignored_users.py": -1,
        }
        for path, group in expected.items():
            source = read_source(path)
            self.assertIn("StopPropagation", source, path)
            self.assertRegex(
                source,
                rf"@aera\.on_message\([^\n]*group={group}\)",
                path,
            )

    def test_unsafe_legacy_modules_are_not_loaded(self):
        source = read_source("aera/modules/__init__.py")
        self.assertRegex(source, r"_DISABLED_MODULES\s*=\s*\{[^}]*['\"]eval['\"]")
        self.assertRegex(source, r"_DISABLED_MODULES\s*=\s*\{[^}]*['\"]chatbot['\"]")

    def test_global_owner_controls_are_guarded(self):
        source = read_source("aera/modules/ignored_users.py")
        self.assertIn("from config import OWNER_ID", source)
        self.assertIn("async def _is_owner", source)
        self.assertIn("if not await _is_owner(message)", source)
        self.assertIn("raise StopPropagation", source)
        self.assertIn("async def stop_ignored_callbacks", source)

    def test_warning_filters_are_admin_managed_and_rate_limited(self):
        source = read_source("aera/modules/warn_filters.py")
        self.assertIn("async def _is_admin", source)
        self.assertIn("async def _bot_can_restrict", source)
        self.assertIn("timedelta(seconds=60)", source)
        self.assertIn("limit(50)", source)
        self.assertIn("async def enforce_warn_filters", source)

    def test_automated_moderation_skips_when_admin_status_is_unknown(self):
        group_source = read_source("aera/modules/group_extras.py")
        self.assertIn("async def admin_or_unverified", group_source)
        self.assertIn("await admin_or_unverified(m.chat.id, m.from_user.id)", group_source)
        flood_source = read_source("aera/modules/antiflood.py")
        self.assertIn("async def _admin_or_unverified", flood_source)
        self.assertIn("await _admin_or_unverified(message.chat.id, message.from_user.id)", flood_source)
        warn_source = read_source("aera/modules/warn_filters.py")
        self.assertIn("async def _admin_or_unverified", warn_source)
        self.assertIn("await _admin_or_unverified(message.chat.id, user.id)", warn_source)

    def test_approved_members_bypass_automatic_restrictions(self):
        group_source = read_source("aera/modules/group_extras.py")
        self.assertIn("if await is_approved(m.chat.id, m.from_user.id): return", group_source)
        antiflood_source = read_source("aera/modules/antiflood.py")
        self.assertIn("approval_store.find_one", antiflood_source)
        warn_source = read_source("aera/modules/warn_filters.py")
        self.assertIn("approval_store.find_one", warn_source)
        self.assertIn('filters.command("approval") & filters.group', group_source)

    def test_antiflood_checks_bot_restrict_permission_before_muting(self):
        source = read_source("aera/modules/antiflood.py")
        self.assertIn("async def _bot_can_restrict", source)
        self.assertIn("privileges.can_restrict_members", source)
        self.assertIn("if not await _bot_can_restrict(message.chat.id)", source)

    def test_disabled_command_gate_skips_when_admin_status_is_unknown(self):
        source = read_source("aera/modules/disable_commands.py")
        self.assertIn("async def _admin_or_unverified", source)
        self.assertIn("await _admin_or_unverified(message.chat.id, user.id)", source)

    def test_silent_ban_checks_delete_rights_and_duration_parser_is_bounded(self):
        source = read_source("aera/modules/moderation.py")
        self.assertIn('filters.command(["ban", "sban"])', source)
        self.assertIn('if silent and not await _authorized(message, "can_delete_messages")', source)
        self.assertIn("def _duration_minutes", source)
        self.assertIn("total <= 10080", source)

    def test_reporting_preferences_are_persisted_and_report_reason_is_required(self):
        preferences = read_source("aera/modules/reporting.py")
        self.assertIn("report_user_settings.update_one", preferences)
        self.assertIn("report_chat_settings.update_one", preferences)
        self.assertIn('filters.command("reporting")', preferences)
        group_source = read_source("aera/modules/group_extras.py")
        self.assertIn("group_reports_enabled(m.chat.id)", group_source)
        self.assertIn("admin_wants_reports(admin.user.id)", group_source)
        self.assertIn("Please include a reason", group_source)
        self.assertIn("You cannot report your own message", group_source)

    def test_unapprove_all_requires_group_owner_and_confirmation(self):
        source = read_source("aera/modules/group_extras.py")
        handler = source.split("async def unapprove_all", 1)[1].split("\n@", 1)[0]
        self.assertIn("member.status != ChatMemberStatus.OWNER", handler)
        self.assertIn('m.command[1].lower() != "confirm"', handler)
        self.assertIn("approval_store.delete_many", handler)

    def test_custom_filters_ignore_bot_messages_and_command_keywords(self):
        source = read_source("aera/modules/group_extras.py")
        self.assertIn("or key.startswith(\"/\")", source)
        self.assertIn("if not m.from_user or m.from_user.is_bot", source)
        self.assertIn("body.startswith(\"/\")", source)

    def test_blacklist_entry_count_and_word_length_are_bounded(self):
        source = read_source("aera/modules/group_extras.py")
        self.assertIn("MAX_BLACKLIST_ENTRIES = 100", source)
        self.assertIn("MAX_BLACKLIST_WORD_LENGTH = 64", source)
        self.assertIn("count >= MAX_BLACKLIST_ENTRIES", source)
        self.assertIn("len(value) > MAX_BLACKLIST_WORD_LENGTH", source)

    def test_group_lock_and_blacklist_listing_are_admin_only_and_bounded(self):
        source = read_source("aera/modules/group_extras.py")
        locks = source.split("async def list_locks", 1)[1].split("\n@", 1)[0]
        blacklist = source.split("async def blacklist_add", 1)[1].split("\n@", 1)[0]
        self.assertIn("require_admin(m)", locks)
        self.assertIn("require_admin(m)", blacklist)
        self.assertIn(".limit(100)", blacklist)

    def test_approved_user_list_requires_group_admin(self):
        source = read_source("aera/modules/group_extras.py")
        handler = source.split("async def approved_list", 1)[1].split("\n@", 1)[0]
        self.assertIn("if not await require_admin(m)", handler)
        self.assertIn(".limit(50)", handler)

    def test_group_extras_treats_chat_owner_as_having_delete_rights(self):
        source = read_source("aera/modules/group_extras.py")
        self.assertIn("if bot_member.status == ChatMemberStatus.OWNER:", source)
        self.assertIn("privileges.can_delete_messages", source)

    def test_sticker_pack_lookup_uses_only_replied_sticker_set(self):
        source = read_source("aera/modules/stickers.py")
        handler = source.split("async def sticker_pack_info", 1)[1].split("\n@", 1)[0]
        self.assertIn("_replied_sticker(message)", handler)
        self.assertIn("sticker.set_name", handler)
        self.assertIn("GetStickerSet(", handler)
        self.assertIn("InputStickerSetShortName(short_name=sticker.set_name)", handler)

    def test_sticker_blacklist_skips_admins_and_approved_users(self):
        source = read_source("aera/modules/sticker_blacklist.py")
        self.assertIn("async def _admin_or_unverified", source)
        self.assertIn("approval_store.find_one", source)
        self.assertIn("if not found or not await _bot_can_delete", source)
        self.assertIn('filters.command("listblacklistedstickers")', source)

    def test_remove_all_notes_requires_group_owner_and_confirmation(self):
        source = read_source("aera/modules/notes.py")
        handler = source.split("async def remove_all_notes", 1)[1].split("\n@", 1)[0]
        self.assertIn("member.status != ChatMemberStatus.OWNER", handler)
        self.assertIn('message.command[1].lower() != "confirm"', handler)
        self.assertIn("notes_store.delete_many", handler)

    def test_federation_bot_owner_counts_as_having_restrict_rights(self):
        source = read_source("aera/modules/federations.py")
        helper = source.split("async def bot_can_restrict", 1)[1].split("\n\n@", 1)[0]
        self.assertIn("bot.status == ChatMemberStatus.OWNER", helper)
        self.assertIn("privileges.can_restrict_members", helper)

    def test_global_cleaner_controls_are_owner_only_and_mongodb_backed(self):
        source = read_source("aera/modules/cleaner.py")
        self.assertIn("from config import OWNER_ID", source)
        self.assertIn("async def _is_owner", source)
        self.assertIn('filters.command("globalignoreblue") & filters.private', source)
        self.assertIn('filters.command("globalunignoreblue") & filters.private', source)
        self.assertIn('filters.command("globalblue") & filters.private', source)
        self.assertIn('global_cleaner.find_one({"_id": "settings"})', source)

    def test_google_search_uses_fixed_api_and_bounded_query(self):
        source = read_source("aera/modules/google_search.py")
        self.assertIn('GOOGLE_SEARCH_API = "https://www.googleapis.com/customsearch/v1"', source)
        self.assertIn("MAX_QUERY_LENGTH = 160", source)
        self.assertIn("MAX_RESULTS = 5", source)
        self.assertIn('parsed.scheme not in ("http", "https")', source)
        self.assertIn("httpx.Timeout(10.0, connect=4.0)", source)

    def test_pingall_is_owner_only_and_uses_bounded_fixed_endpoints(self):
        source = read_source("aera/modules/ping.py")
        self.assertIn('from config import OWNER_ID, OWNER_USERNAME', source)
        self.assertIn('@aera.on_cmd("pingall")', source)
        self.assertIn("httpx.Timeout(5.0, connect=3.0)", source)
        self.assertIn("asyncio.gather", source)
        self.assertIn('"https://api.telegram.org"', source)
        self.assertIn('"https://api.github.com"', source)

    def test_echo_is_admin_only_plain_text_and_length_bounded(self):
        source = read_source("aera/modules/echo.py")
        self.assertIn('filters.command("echo") & filters.group', source)
        self.assertIn("await _is_admin(", source)
        self.assertIn("ParseMode.DISABLED", source)
        self.assertIn("len(text) > 4000", source)
        self.assertIn("await _bot_can_delete", source)

    def test_warning_filter_admin_verification_fails_closed(self):
        source = read_source("aera/modules/warn_filters.py")
        self.assertRegex(
            source,
            r"except RPCError:\s*# Fail closed: never treat an unverifiable sender as an administrator\.\s*return False",
        )

    def test_admin_invite_and_photo_operations_are_bounded(self):
        source = read_source("aera/modules/admin.py")
        self.assertIn("create_chat_invite_link", source)
        self.assertNotIn("export_chat_invite_link", source)
        self.assertIn("MAX_GROUP_PHOTO_BYTES", source)
        self.assertIn("os.path.getsize(path)", source)

    def test_sticker_blacklist_checks_delete_permission(self):
        source = read_source("aera/modules/sticker_blacklist.py")
        self.assertIn("async def _bot_can_delete", source)
        self.assertIn("not await _bot_can_delete(message.chat.id)", source)

    def test_zip_extraction_rejects_unsafe_paths_and_symlinks(self):
        source = read_source("aera/modules/zip_tools.py")
        self.assertIn("is_absolute()", source)
        self.assertIn('".." in', source)
        self.assertIn("stat.S_ISLNK", source)

    def test_media_notes_use_file_ids_and_bounded_captions(self):
        source = read_source("aera/modules/notes.py")
        for media_method in (
            "send_photo", "send_animation", "send_video", "send_document",
            "send_audio", "send_voice", "send_video_note", "send_sticker",
        ):
            self.assertIn(f'"{media_method.split("send_")[1]}"', source)
        self.assertIn('[:1024]', source)


if __name__ == "__main__":
    unittest.main()
