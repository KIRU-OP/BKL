"""Unit tests for startup configuration and MongoDB preflight checks."""
import asyncio
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock


STARTUP_PATH = Path(__file__).resolve().parents[1] / "aera" / "startup_checks.py"
SPEC = importlib.util.spec_from_file_location("aera_startup_checks_test", STARTUP_PATH)
STARTUP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STARTUP)


class StartupChecksTests(unittest.TestCase):
    def test_missing_settings_are_reported_by_name_only(self):
        config = SimpleNamespace(
            API_ID=123,
            API_HASH="",
            BOT_TOKEN="",
            OWNER_ID=0,
            MONGO_URL="",
        )
        self.assertEqual(
            STARTUP.missing_required_settings(config),
            ["API_HASH", "BOT_TOKEN", "OWNER_ID", "MONGO_URL"],
        )

    def test_complete_config_has_no_missing_settings(self):
        config = SimpleNamespace(
            API_ID=123,
            API_HASH="hash",
            BOT_TOKEN="token",
            OWNER_ID=456,
            MONGO_URL="mongodb://example.invalid",
        )
        self.assertEqual(STARTUP.missing_required_settings(config), [])

    def test_bounded_integer_settings_use_defaults_and_clamp(self):
        self.assertEqual(STARTUP.bounded_int_setting("invalid", 20, 1, 100), 20)
        self.assertEqual(STARTUP.bounded_int_setting("", 20, 1, 100), 20)
        self.assertEqual(STARTUP.bounded_int_setting("0", 20, 1, 100), 1)
        self.assertEqual(STARTUP.bounded_int_setting("500", 20, 1, 100), 100)
        self.assertEqual(STARTUP.bounded_int_setting("45", 20, 1, 100), 45)
        self.assertEqual(STARTUP.bounded_int_setting("2.5", 20, 1, 100), 20)

    def test_bounded_integer_default_is_also_clamped(self):
        self.assertEqual(STARTUP.bounded_int_setting(None, 0, 1, 100), 1)
        self.assertEqual(STARTUP.bounded_int_setting(None, 500, 1, 100), 100)

    def test_bounded_integer_rejects_invalid_bounds(self):
        with self.assertRaises(ValueError):
            STARTUP.bounded_int_setting("10", 5, 20, 1)
        with self.assertRaises(TypeError):
            STARTUP.bounded_int_setting("10", "5", 1, 20)

    def test_mongo_ping_success(self):
        client = SimpleNamespace(
            admin=SimpleNamespace(command=AsyncMock(return_value={"ok": 1}))
        )
        asyncio.run(STARTUP.verify_mongo_connection(client))
        client.admin.command.assert_awaited_once_with("ping")

    def test_mongo_ping_failure_hides_driver_error_details(self):
        client = SimpleNamespace(
            admin=SimpleNamespace(command=AsyncMock(side_effect=OSError("private connection detail")))
        )
        with self.assertRaisesRegex(RuntimeError, "MongoDB is unavailable"):
            asyncio.run(STARTUP.verify_mongo_connection(client))


if __name__ == "__main__":
    unittest.main()
