"""Focused tests for profile, moderation, and group helper behavior."""
import importlib.util
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from pyrogram.enums import ChatMemberStatus


ROOT = Path(__file__).resolve().parents[1]


class FakeClient:
    def __init__(self):
        self.me = SimpleNamespace(id=999)

    def on_message(self, *args, **kwargs):
        return lambda function: function


def load_aera_module(relative_path, module_name, database_names):
    client = FakeClient()
    fake_aera = ModuleType("aera")
    fake_aera.__path__ = []
    fake_aera.aera = client
    fake_aera.LOGGER = logging.getLogger("aera-test")
    fake_aera.OWNER = 123
    fake_database = ModuleType("aera.database")
    fake_database.__path__ = []
    fake_db_module = ModuleType("aera.database.aera")
    for name in database_names:
        setattr(fake_db_module, name, object())

    modules = {
        "aera": fake_aera,
        "aera.database": fake_database,
        "aera.database.aera": fake_db_module,
    }
    with patch.dict(sys.modules, modules):
        path = ROOT / relative_path
        spec = importlib.util.spec_from_file_location(module_name, path)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
    return loaded, client


PROFILE, PROFILE_CLIENT = load_aera_module(
    "aera/modules/profile.py", "aera_profile_test_module", ["user_profiles"]
)
PROFILE.user_profiles = SimpleNamespace(find_one=AsyncMock())
MODERATION, MODERATION_CLIENT = load_aera_module(
    "aera/modules/moderation.py",
    "aera_moderation_test_module",
    ["warnings", "action_logs", "group_settings"],
)
GROUP_EXTRAS, GROUP_CLIENT = load_aera_module(
    "aera/modules/group_extras.py",
    "aera_group_extras_test_module",
    ["group_settings", "custom_filters", "blacklist", "approvals", "reports", "user_profiles", "action_logs", "report_user_settings", "report_chat_settings"],
)
WELCOME, WELCOME_CLIENT = load_aera_module(
    "aera/modules/welcome.py", "aera_welcome_test_module", ["welcome"]
)
WELCOME.welcome_store = SimpleNamespace(update_one=AsyncMock())
AFK, AFK_CLIENT = load_aera_module(
    "aera/modules/afk.py", "aera_afk_test_module", ["afk"]
)
NOTES, NOTES_CLIENT = load_aera_module(
    "aera/modules/notes.py", "aera_notes_test_module", ["notes"]
)
FAKE_HTTPX = ModuleType("httpx")
FAKE_HTTPX.HTTPError = Exception
FAKE_HTTPX.Timeout = object
FAKE_HTTPX.AsyncClient = object
with patch.dict(sys.modules, {"httpx": FAKE_HTTPX}):
    UTILITIES, UTILITIES_CLIENT = load_aera_module(
        "aera/modules/utilities.py", "aera_utilities_test_module", ["utility_logs"]
    )


class ProfileHelperTests(unittest.IsolatedAsyncioTestCase):
    async def test_reply_target_takes_precedence(self):
        target = SimpleNamespace(id=456)
        message = SimpleNamespace(reply_to_message=SimpleNamespace(from_user=target), command=["me"])
        self.assertIs(await PROFILE._target_user(message), target)

    async def test_own_profile_is_default_target(self):
        user = SimpleNamespace(id=123)
        message = SimpleNamespace(reply_to_message=None, command=["me"], from_user=user)
        self.assertIs(await PROFILE._target_user(message), user)

    async def test_profile_output_escapes_user_content(self):
        user = SimpleNamespace(id=123, first_name="<Alice>", last_name="<Admin>")
        message = SimpleNamespace(reply_to_message=None, command=["me"], from_user=user, reply_text=AsyncMock())
        PROFILE.user_profiles.find_one = AsyncMock(return_value={"about": "<script>hello</script>"})
        await PROFILE._show_profile(message, "about", "about")
        rendered = message.reply_text.await_args.args[0]
        self.assertIn("&lt;Alice&gt;", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertNotIn("<script>", rendered)


class ModerationAuthorizationTests(unittest.IsolatedAsyncioTestCase):
    def make_message(self):
        return SimpleNamespace(
            chat=SimpleNamespace(id=-100123),
            from_user=SimpleNamespace(id=321),
            reply_text=AsyncMock(),
        )

    async def test_bot_missing_restrict_permission_is_denied(self):
        actor = SimpleNamespace(
            status=ChatMemberStatus.ADMINISTRATOR,
            privileges=SimpleNamespace(can_restrict_members=True),
        )
        bot = SimpleNamespace(
            status=ChatMemberStatus.ADMINISTRATOR,
            privileges=SimpleNamespace(can_restrict_members=False),
        )
        MODERATION_CLIENT.get_chat_member = AsyncMock(side_effect=[actor, bot])
        message = self.make_message()
        self.assertFalse(await MODERATION._authorized(message, "can_restrict_members"))
        self.assertIn("I need the can restrict members permission", message.reply_text.await_args.args[0])

    async def test_actor_and_bot_with_required_right_are_authorized(self):
        actor = SimpleNamespace(
            status=ChatMemberStatus.ADMINISTRATOR,
            privileges=SimpleNamespace(can_restrict_members=True),
        )
        bot = SimpleNamespace(
            status=ChatMemberStatus.ADMINISTRATOR,
            privileges=SimpleNamespace(can_restrict_members=True),
        )
        MODERATION_CLIENT.get_chat_member = AsyncMock(side_effect=[actor, bot])
        self.assertTrue(await MODERATION._authorized(self.make_message(), "can_restrict_members"))

    def test_invalid_warning_threshold_falls_back_to_three(self):
        self.assertEqual(MODERATION._warn_limit({"warn_limit": "invalid"}), 3)
        self.assertEqual(MODERATION._warn_limit({"warn_limit": 99}), 10)


class NotesButtonTests(unittest.TestCase):
    def test_only_http_url_buttons_are_preserved(self):
        source = SimpleNamespace(reply_markup=SimpleNamespace(inline_keyboard=[[
            SimpleNamespace(text="Site", url="https://example.com"),
            SimpleNamespace(text="Callback", url=None),
            SimpleNamespace(text="Unsafe", url="javascript:alert(1)"),
        ]]))
        rows = NOTES._extract_url_buttons(source)
        self.assertEqual(rows, [[{"text": "Site", "url": "https://example.com"}]])
        keyboard = NOTES._build_url_keyboard(rows)
        self.assertEqual(keyboard.inline_keyboard[0][0].url, "https://example.com")


class AfkDurationTests(unittest.TestCase):
    def test_elapsed_duration_formats_days_hours_and_minutes(self):
        since = datetime.now(timezone.utc) - timedelta(days=1, hours=2, minutes=3, seconds=4)
        self.assertEqual(AFK._format_duration(since), "1d 2h 3m")

    def test_naive_utc_datetime_and_missing_timestamp_are_safe(self):
        since = datetime.utcnow() - timedelta(hours=1, minutes=5)
        self.assertTrue(AFK._format_duration(since).startswith("1h"))
        self.assertEqual(AFK._format_duration(None), "an unknown time")


class WelcomeTemplateTests(unittest.IsolatedAsyncioTestCase):
    async def test_template_escapes_user_and_chat_placeholders(self):
        user = SimpleNamespace(id=55, first_name="<User>")
        rendered = WELCOME._render_template(
            "Welcome {mention} to {title}", user, "<Group>"
        )
        self.assertIn("&lt;User&gt;", rendered)
        self.assertIn("&lt;Group&gt;", rendered)
        self.assertNotIn("<Group>", rendered)

    async def test_welcome_media_and_url_buttons_are_extracted(self):
        source = SimpleNamespace(
            photo=SimpleNamespace(file_id="photo-file"),
            animation=None,
            video=None,
            document=None,
            audio=None,
            voice=None,
            reply_markup=SimpleNamespace(inline_keyboard=[[
                SimpleNamespace(text="Visit", url="https://example.com"),
                SimpleNamespace(text="Callback", url=None),
            ]]),
        )
        self.assertEqual(WELCOME._extract_media(source), ("photo", "photo-file"))
        sticker_source = SimpleNamespace(
            sticker=SimpleNamespace(file_id="sticker-file"),
            photo=None, animation=None, video=None, document=None,
            audio=None, voice=None, video_note=None,
        )
        self.assertEqual(
            WELCOME._extract_media(sticker_source), ("sticker", "sticker-file")
        )
        self.assertEqual(
            WELCOME._extract_buttons(source),
            [[{"text": "Visit", "url": "https://example.com"}]],
        )

    async def test_service_message_cleanup_requires_setting_and_bot_right(self):
        message = SimpleNamespace(chat=SimpleNamespace(id=-100123), delete=AsyncMock())
        WELCOME._bot_can_delete = AsyncMock(return_value=False)
        await WELCOME._clean_service_message(message, {"clean_service_messages": True})
        message.delete.assert_not_awaited()
        WELCOME._bot_can_delete = AsyncMock(return_value=True)
        await WELCOME._clean_service_message(message, {"clean_service_messages": True})
        message.delete.assert_awaited_once()

    async def test_reset_welcome_preserves_goodbye_field(self):
        WELCOME._can_configure = AsyncMock(return_value=True)
        message = SimpleNamespace(
            chat=SimpleNamespace(id=-100123),
            reply_text=AsyncMock(),
        )
        await WELCOME.delete_welcome(None, message)
        update = WELCOME.welcome_store.update_one.await_args.args[1]
        self.assertIn("text", update["$unset"])
        self.assertIn("media_kind", update["$unset"])
        self.assertIn("media_file_id", update["$unset"])
        self.assertIn("buttons", update["$unset"])
        self.assertNotIn("goodbye_text", update["$unset"])


class SymbolicMathUrlTests(unittest.TestCase):
    def test_operation_and_expression_are_fixed_and_url_encoded(self):
        url = UTILITIES._newton_url("derive", "x^2+2x")
        self.assertEqual(
            url,
            "https://newton.vercel.app/api/v2/derive/x%5E2%2B2x",
        )
        tangent = UTILITIES._newton_url("tangent", "2|x^3")
        self.assertTrue(tangent.endswith("/tangent/2%7Cx%5E3"))

    def test_symbolic_math_rejects_unknown_operations_and_long_expressions(self):
        with self.assertRaises(ValueError):
            UTILITIES._newton_url("delete", "x")
        with self.assertRaises(ValueError):
            UTILITIES._newton_url("derive", "x" * 121)


class ModerationDurationTests(unittest.TestCase):
    def test_duration_parser_accepts_minutes_hours_days_and_combinations(self):
        self.assertEqual(MODERATION._duration_minutes("30m"), 30)
        self.assertEqual(MODERATION._duration_minutes("2h"), 120)
        self.assertEqual(MODERATION._duration_minutes("1d2h30m"), 1590)
        self.assertEqual(MODERATION._duration_minutes("45"), 45)

    def test_duration_parser_rejects_invalid_or_over_seven_days(self):
        self.assertIsNone(MODERATION._duration_minutes("2weeks"))
        self.assertIsNone(MODERATION._duration_minutes("0m"))
        self.assertIsNone(MODERATION._duration_minutes("8d"))


class WarnStrengthTests(unittest.IsolatedAsyncioTestCase):
    async def test_soft_strength_kicks_and_allows_rejoin(self):
        MODERATION_CLIENT.ban_chat_member = AsyncMock()
        MODERATION_CLIENT.unban_chat_member = AsyncMock()
        action = await MODERATION._apply_warn_limit(-100123, 456, {"warn_strength": "soft"})
        self.assertEqual(action, "kick")
        MODERATION_CLIENT.ban_chat_member.assert_awaited_once_with(-100123, 456)
        MODERATION_CLIENT.unban_chat_member.assert_awaited_once_with(-100123, 456)

    async def test_strong_strength_keeps_ban(self):
        MODERATION_CLIENT.ban_chat_member = AsyncMock()
        MODERATION_CLIENT.unban_chat_member = AsyncMock()
        action = await MODERATION._apply_warn_limit(-100123, 456, {"warn_strength": "strong"})
        self.assertEqual(action, "ban")
        MODERATION_CLIENT.ban_chat_member.assert_awaited_once_with(-100123, 456)
        MODERATION_CLIENT.unban_chat_member.assert_not_awaited()


class GroupExtraHelperTests(unittest.IsolatedAsyncioTestCase):
    async def test_reply_target_is_used_for_group_commands(self):
        target = SimpleNamespace(id=777)
        message = SimpleNamespace(reply_to_message=SimpleNamespace(from_user=target), command=["approve"])
        self.assertIs(await GROUP_EXTRAS.target_user(message), target)

    async def test_bot_delete_permission_is_checked(self):
        GROUP_CLIENT.get_chat_member = AsyncMock(return_value=SimpleNamespace(
            status=ChatMemberStatus.ADMINISTRATOR,
            privileges=SimpleNamespace(can_delete_messages=True),
        ))
        self.assertTrue(await GROUP_EXTRAS.bot_can_delete(-100123))


    def test_custom_filter_preserves_only_http_url_buttons(self):
        source = SimpleNamespace(
            photo=SimpleNamespace(file_id="photo-id"),
            animation=None, video=None, document=None, audio=None,
            voice=None, video_note=None, sticker=None,
            reply_markup=SimpleNamespace(inline_keyboard=[[
                SimpleNamespace(text="Site", url="https://example.com"),
                SimpleNamespace(text="Callback", url=None),
            ]]),
        )
        self.assertEqual(GROUP_EXTRAS._filter_media(source), ("photo", "photo-id"))
        self.assertEqual(
            GROUP_EXTRAS._filter_buttons(source),
            [[{"text": "Site", "url": "https://example.com"}]],
        )
        keyboard = GROUP_EXTRAS._filter_keyboard(GROUP_EXTRAS._filter_buttons(source))
        self.assertEqual(keyboard.inline_keyboard[0][0].url, "https://example.com")

if __name__ == "__main__":
    unittest.main()
