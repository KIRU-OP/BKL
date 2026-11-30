"""Pyrogram-native group administration tools adapted for Aera.

Feature parity work based on GojoRobot (GPL-3.0); behavior is reimplemented
for BKL's Pyrogram + MongoDB runtime.
"""
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatMembersFilter
from pyrogram.errors import RPCError
from pyrogram.types import ChatPrivileges
import tempfile
import os
from aera import aera

MAX_GROUP_PHOTO_BYTES = 10 * 1024 * 1024

async def _member(chat_id, user_id):
    try:
        return await aera.get_chat_member(chat_id, user_id)
    except RPCError:
        return None

async def _require_right(message, right):
    if not message.from_user:
        await message.reply_text("This command needs an admin account.")
        return False
    actor = await _member(message.chat.id, message.from_user.id)
    if not actor or actor.status not in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
        await message.reply_text("Only group admins can use this command.")
        return False
    if actor.status != ChatMemberStatus.OWNER and not bool(getattr(getattr(actor, "privileges", None), right, False)):
        await message.reply_text(f"You need the {right.replace(chr(95), chr(32))} permission.")
        return False
    bot = await _member(message.chat.id, aera.me.id)
    if not bot or bot.status not in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
        await message.reply_text("I need administrator rights in this group.")
        return False
    if bot.status != ChatMemberStatus.OWNER and not bool(getattr(getattr(bot, "privileges", None), right, False)):
        await message.reply_text(f"I need the {right.replace(chr(95), chr(32))} permission.")
        return False
    return True

async def _target(message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    if len(message.command) > 1:
        raw = message.command[1].strip()
        try:
            return await aera.get_users(int(raw))
        except (ValueError, RPCError):
            try:
                return await aera.get_users(raw)
            except RPCError:
                return None
    return None

@aera.on_message(filters.command(["admins", "admincache"]) & filters.group)
async def list_admins(_, message):
    if not await _require_right(message, "can_manage_chat"):
        return
    lines = []
    async for member in aera.get_chat_members(message.chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
        user = member.user
        role = "Owner" if member.status == ChatMemberStatus.OWNER else "Admin"
        lines.append(f"• {user.mention} — {role}")
    await message.reply_text("Group admins:\n" + ("\n".join(lines) if lines else "No admins found."))

@aera.on_message(filters.command("promote") & filters.group)
async def promote_member(_, message):
    if not await _require_right(message, "can_promote_members"):
        return
    user = await _target(message)
    if not user:
        return await message.reply_text("Reply to a member or provide their user ID.")
    if user.id == aera.me.id:
        return await message.reply_text("I cannot promote myself.")
    target_member = await _member(message.chat.id, user.id)
    if target_member and target_member.status == ChatMemberStatus.OWNER:
        return await message.reply_text("The group owner cannot be promoted.")
    try:
        actor = await _member(message.chat.id, message.from_user.id)
        bot = await _member(message.chat.id, aera.me.id)
        if not actor or not bot:
            return await message.reply_text("Administrator permissions changed; try again.")
        actor_priv = getattr(actor, "privileges", None)
        bot_priv = getattr(bot, "privileges", None)
        def allowed(right):
            actor_ok = actor.status == ChatMemberStatus.OWNER or bool(getattr(actor_priv, right, False))
            bot_ok = bot.status == ChatMemberStatus.OWNER or bool(getattr(bot_priv, right, False))
            return actor_ok and bot_ok
        privileges = ChatPrivileges(
            can_manage_chat=allowed("can_manage_chat"),
            can_delete_messages=allowed("can_delete_messages"),
            can_manage_video_chats=allowed("can_manage_video_chats"),
            can_restrict_members=allowed("can_restrict_members"),
            can_promote_members=False,
            can_change_info=allowed("can_change_info"),
            can_invite_users=allowed("can_invite_users"),
            can_pin_messages=allowed("can_pin_messages"),
            is_anonymous=False,
        )
        if not any((privileges.can_delete_messages, privileges.can_manage_video_chats,
                    privileges.can_restrict_members, privileges.can_invite_users,
                    privileges.can_pin_messages)):
            return await message.reply_text("You and the bot do not share any promotable admin rights.")
        await aera.promote_chat_member(message.chat.id, user.id, privileges=privileges)
        await message.reply_text(f"Promoted {user.mention} to admin.")
    except RPCError as exc:
        await message.reply_text(f"Promotion failed: {exc}")

@aera.on_message(filters.command("demote") & filters.group)
async def demote_member(_, message):
    if not await _require_right(message, "can_promote_members"):
        return
    user = await _target(message)
    if not user:
        return await message.reply_text("Reply to an admin or provide their user ID.")
    if user.id == aera.me.id:
        return await message.reply_text("I cannot demote myself.")
    target_member = await _member(message.chat.id, user.id)
    if target_member and target_member.status == ChatMemberStatus.OWNER:
        return await message.reply_text("The group owner cannot be demoted.")
    try:
        privileges = ChatPrivileges(
            can_manage_chat=False, can_delete_messages=False,
            can_manage_video_chats=False, can_restrict_members=False,
            can_promote_members=False, can_change_info=False,
            can_post_messages=False, can_edit_messages=False,
            can_invite_users=False, can_pin_messages=False, is_anonymous=False,
        )
        await aera.promote_chat_member(message.chat.id, user.id, privileges=privileges)
        await message.reply_text(f"Demoted {user.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Demotion failed: {exc}")

@aera.on_message(filters.command("pin") & filters.group)
async def pin_replied(_, message):
    if not await _require_right(message, "can_pin_messages"):
        return
    if not message.reply_to_message:
        return await message.reply_text("Reply to the message you want to pin.")
    try:
        await aera.pin_chat_message(message.chat.id, message.reply_to_message.id, disable_notification=True)
        await message.reply_text("Message pinned.")
    except RPCError as exc:
        await message.reply_text(f"Pin failed: {exc}")

@aera.on_message(filters.command("unpin") & filters.group)
async def unpin_replied(_, message):
    if not await _require_right(message, "can_pin_messages"):
        return
    try:
        message_id = message.reply_to_message.id if message.reply_to_message else None
        await aera.unpin_chat_message(message.chat.id, message_id)
        await message.reply_text("Message unpinned.")
    except RPCError as exc:
        await message.reply_text(f"Unpin failed: {exc}")

@aera.on_message(filters.command("setgtitle") & filters.group)
async def set_group_title(_, message):
    if not await _require_right(message, "can_change_info"):
        return
    title = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not title:
        return await message.reply_text("Usage: /setgtitle New group title")
    try:
        await aera.set_chat_title(message.chat.id, title[:128])
        await message.reply_text("Group title updated.")
    except RPCError as exc:
        await message.reply_text(f"Title update failed: {exc}")

@aera.on_message(filters.command("setdescription") & filters.group)
async def set_group_description(_, message):
    if not await _require_right(message, "can_change_info"):
        return
    description = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not description:
        return await message.reply_text("Usage: /setdescription Group description")
    try:
        await aera.set_chat_description(message.chat.id, description[:255])
        await message.reply_text("Group description updated.")
    except RPCError as exc:
        await message.reply_text(f"Description update failed: {exc}")

@aera.on_message(filters.command("invitelink") & filters.group)
async def invite_link(_, message):
    if not await _require_right(message, "can_invite_users"):
        return
    try:
        invite = await aera.create_chat_invite_link(message.chat.id)
        await message.reply_text(f"Group invite link: {invite.invite_link}")
    except RPCError as exc:
        await message.reply_text(f"Could not create invite link: {exc}")

@aera.on_message(filters.command("title") & filters.group)
async def set_admin_title(_, message):
    if not await _require_right(message, "can_promote_members"):
        return
    user = await _target(message)
    if message.reply_to_message:
        parts = message.text.split(None, 1)
        custom_title = parts[1].strip() if len(parts) > 1 else ""
    else:
        args = message.text.split(None, 2)
        custom_title = args[2].strip() if len(args) > 2 else ""
    if not user or not custom_title:
        return await message.reply_text("Reply to an admin: /title Custom title")
    try:
        await aera.set_administrator_title(message.chat.id, user.id, custom_title[:16])
        await message.reply_text(f"Admin title updated for {user.mention}.")
    except RPCError as exc:
        await message.reply_text(f"Title update failed: {exc}")


@aera.on_message(filters.command("setgpic") & filters.group)
async def set_group_photo(_, message):
    if not await _require_right(message, "can_change_info"):
        return
    source = message.reply_to_message
    if not source or not source.photo:
        return await message.reply_text("Reply to a photo with /setgpic.")
    if source.photo.file_size and source.photo.file_size > MAX_GROUP_PHOTO_BYTES:
        return await message.reply_text("Group photo must be 10 MB or smaller.")
    try:
        with tempfile.TemporaryDirectory(prefix="aera_group_photo_") as folder:
            path = await aera.download_media(source, file_name=folder + "/")
            if not path or not os.path.isfile(path):
                return await message.reply_text("Could not download that photo.")
            if os.path.getsize(path) > MAX_GROUP_PHOTO_BYTES:
                return await message.reply_text("Downloaded photo exceeds the 10 MB limit.")
            await aera.set_chat_photo(message.chat.id, photo=path)
        await message.reply_text("Group photo updated.")
    except RPCError as exc:
        await message.reply_text(f"Photo update failed: {exc}")

@aera.on_message(filters.command("delgpic") & filters.group)
async def delete_group_photo(_, message):
    if not await _require_right(message, "can_change_info"):
        return
    try:
        await aera.delete_chat_photo(message.chat.id)
        await message.reply_text("Group photo removed.")
    except RPCError as exc:
        await message.reply_text(f"Could not remove group photo: {exc}")
__all__ = [
    "list_admins", "promote_member", "demote_member", "pin_replied",
    "unpin_replied", "set_group_title", "set_group_description",
    "invite_link", "set_admin_title", "set_group_photo", "delete_group_photo",
]