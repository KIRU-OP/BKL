"""Regression checks for the Pyrogram version pinned by BKL."""
import inspect
import unittest
from builtins import StopAsyncIteration

from pyrogram import Client, StopPropagation, filters
from pyrogram.enums import ChatMemberStatus, ChatMembersFilter, ChatType
from pyrogram.types import ChatPrivileges
from pyrogram.raw.functions.messages import GetStickerSet
from pyrogram.raw.types import InputStickerSetShortName


class PyrogramCompatibilityTests(unittest.TestCase):
    def test_stop_propagation_is_available_for_ignored_user_gate(self):
        self.assertTrue(issubclass(StopPropagation, StopAsyncIteration))

    def test_promote_chat_member_uses_privileges_object(self):
        parameters = inspect.signature(Client.promote_chat_member).parameters
        self.assertIn("privileges", parameters)
        self.assertNotIn("can_delete_messages", parameters)

    def test_chat_privileges_supports_expected_rights(self):
        parameters = inspect.signature(ChatPrivileges).parameters
        for name in (
            "can_manage_chat",
            "can_delete_messages",
            "can_manage_video_chats",
            "can_restrict_members",
            "can_promote_members",
            "can_change_info",
            "can_invite_users",
            "can_pin_messages",
            "is_anonymous",
        ):
            self.assertIn(name, parameters)

    def test_admin_enums_exist(self):
        self.assertTrue(hasattr(ChatMemberStatus, "OWNER"))
        self.assertTrue(hasattr(ChatMemberStatus, "ADMINISTRATOR"))
        self.assertTrue(hasattr(ChatMembersFilter, "ADMINISTRATORS"))

    def test_handlers_use_available_client_methods(self):
        for name in (
            "promote_chat_member",
            "set_administrator_title",
            "pin_chat_message",
            "unpin_chat_message",
            "set_chat_title",
            "set_chat_description",
            "set_chat_photo",
            "delete_chat_photo",
            "create_chat_invite_link",
            "send_voice",
            "send_photo",
            "send_animation",
            "send_video",
            "send_document",
            "send_audio",
            "send_video_note",
            "send_sticker",
            "on_callback_query",
        ):
            self.assertTrue(hasattr(Client, name), name)

    def test_message_filters_used_by_aera_exist(self):
        for name in ("incoming", "service", "left_chat_member", "new_chat_members", "group"):
            self.assertTrue(hasattr(filters, name), name)

    def test_regex_filter_accepts_flags(self):
        result = filters.regex(r"^ok$", flags=0)
        self.assertIsNotNone(result)

    def test_raw_sticker_set_lookup_types_exist(self):
        self.assertTrue(callable(GetStickerSet))
        self.assertTrue(callable(InputStickerSetShortName))
        self.assertTrue(hasattr(Client, "invoke"))

    def test_connection_and_federation_api_compatibility(self):
        self.assertTrue(hasattr(ChatType, "GROUP"))
        self.assertTrue(hasattr(ChatType, "SUPERGROUP"))
        self.assertTrue(hasattr(ChatMemberStatus, "LEFT"))
        self.assertTrue(hasattr(ChatMemberStatus, "BANNED"))
        for name in (
            "get_chat",
            "get_chat_member",
            "get_chat_members",
            "ban_chat_member",
            "unban_chat_member",
        ):
            self.assertTrue(hasattr(Client, name), name)


if __name__ == "__main__":
    unittest.main()
