"""Behavioral tests for atomic karma vote transitions."""
import importlib.util
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from pymongo.errors import DuplicateKeyError


ROOT = Path(__file__).resolve().parents[1]


class FakeClient:
    def on_message(self, *args, **kwargs):
        return lambda function: function


def load_karma_module():
    fake_aera = ModuleType("aera")
    fake_aera.aera = FakeClient()
    fake_database = ModuleType("aera.database")
    fake_database.__path__ = []
    fake_db_module = ModuleType("aera.database.aera")
    fake_db_module.karma = object()
    fake_db_module.karma_votes = object()
    with patch.dict(sys.modules, {
        "aera": fake_aera,
        "aera.database": fake_database,
        "aera.database.aera": fake_db_module,
    }):
        path = ROOT / "aera" / "modules" / "karma.py"
        spec = importlib.util.spec_from_file_location("aera_karma_test_module", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


KARMA = load_karma_module()


def make_message():
    voter = SimpleNamespace(id=101, is_bot=False)
    target = SimpleNamespace(id=202, is_bot=False, mention="Target")
    return SimpleNamespace(
        from_user=voter,
        reply_to_message=SimpleNamespace(from_user=target),
        chat=SimpleNamespace(id=-100123),
        reply_text=AsyncMock(),
    )


class KarmaVoteTests(unittest.IsolatedAsyncioTestCase):
    async def test_changing_upvote_to_downvote_applies_delta_minus_two(self):
        message = make_message()
        votes = SimpleNamespace(
            find_one_and_update=AsyncMock(return_value={"vote": 1})
        )
        store = SimpleNamespace(
            update_one=AsyncMock(),
            find_one=AsyncMock(return_value={"points": -1}),
        )
        with patch.object(KARMA, "karma_votes", votes), patch.object(KARMA, "karma_store", store):
            await KARMA._apply_vote(message, -1)

        update = store.update_one.await_args.args[1]
        self.assertEqual(update["$inc"]["points"], -2)
        votes.find_one_and_update.assert_awaited_once()
        message.reply_text.assert_awaited_once()

    async def test_duplicate_same_vote_does_not_change_points(self):
        message = make_message()
        votes = SimpleNamespace(
            find_one_and_update=AsyncMock(return_value={"vote": 1})
        )
        store = SimpleNamespace(update_one=AsyncMock(), find_one=AsyncMock())
        with patch.object(KARMA, "karma_votes", votes), patch.object(KARMA, "karma_store", store):
            await KARMA._apply_vote(message, 1)

        store.update_one.assert_not_awaited()
        message.reply_text.assert_awaited_once_with("Your vote is already recorded.")

    async def test_concurrent_first_vote_retries_after_unique_index_race(self):
        message = make_message()
        votes = SimpleNamespace(
            find_one_and_update=AsyncMock(
                side_effect=[DuplicateKeyError("duplicate vote"), {"vote": 1}]
            )
        )
        store = SimpleNamespace(
            update_one=AsyncMock(),
            find_one=AsyncMock(return_value={"points": -1}),
        )
        with patch.object(KARMA, "karma_votes", votes), patch.object(KARMA, "karma_store", store):
            await KARMA._apply_vote(message, -1)

        self.assertEqual(votes.find_one_and_update.await_count, 2)
        self.assertFalse(votes.find_one_and_update.await_args_list[1].kwargs["upsert"])
        self.assertEqual(store.update_one.await_args.args[1]["$inc"]["points"], -2)


if __name__ == "__main__":
    unittest.main()
