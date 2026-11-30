"""Aera federation management backed by MongoDB (adapted for Pyrogram 2.x)."""
from datetime import datetime, timezone
from uuid import uuid4

from pyrogram import StopPropagation, filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.errors import RPCError

from aera import aera
from aera.database.aera import federations, federation_bans


def now():
    return datetime.now(timezone.utc)


async def member(chat_id, user_id):
    try:
        return await aera.get_chat_member(chat_id, user_id)
    except RPCError:
        return None


async def is_owner(chat_id, user_id):
    item = await member(chat_id, user_id)
    return bool(item and item.status == ChatMemberStatus.OWNER)


async def current_fed(chat_id):
    return await federations.find_one({"chats": chat_id})


async def target_id(message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user.id
    if len(message.command) > 1:
        try:
            return int(message.command[1])
        except ValueError:
            try:
                return (await aera.get_users(message.command[1])).id
            except RPCError:
                return None
    return None


async def fed_admin(message, fed):
    if not message.from_user or not await is_owner(message.chat.id, message.from_user.id):
        await message.reply_text("Only the current group owner can use federation moderation.")
        return False
    if message.from_user.id not in fed.get("admins", []):
        await message.reply_text("You are not a federation admin.")
        return False
    return True


async def bot_can_restrict(chat_id):
    bot = await member(chat_id, aera.me.id)
    if not bot:
        return False
    if bot.status == ChatMemberStatus.OWNER:
        return True
    privileges = getattr(bot, "privileges", None)
    return bool(
        bot.status == ChatMemberStatus.ADMINISTRATOR
        and privileges
        and privileges.can_restrict_members
    )


@aera.on_message(filters.command("newfed") & filters.group)
async def newfed(_, m):
    if not m.from_user or not await is_owner(m.chat.id, m.from_user.id):
        return await m.reply_text("Only the group owner can create a federation.")
    if await current_fed(m.chat.id):
        return await m.reply_text("This group already belongs to a federation.")
    name = m.text.split(None, 1)[1].strip()[:64] if len(m.command) > 1 else ""
    if not name:
        return await m.reply_text("Usage: /newfed <name>")
    fid = uuid4().hex[:12]
    await federations.insert_one({"_id": fid, "name": name, "owner_id": m.from_user.id,
                                  "admins": [m.from_user.id], "chats": [m.chat.id],
                                  "created_at": now()})
    await m.reply_text(f"Federation created: <code>{fid}</code>\nUse /joinfed {fid} in another group.")


@aera.on_message(filters.command("joinfed") & filters.group)
async def joinfed(_, m):
    if not m.from_user or not await is_owner(m.chat.id, m.from_user.id):
        return await m.reply_text("Only the group owner can connect this group.")
    if await current_fed(m.chat.id):
        return await m.reply_text("This group already belongs to a federation.")
    if len(m.command) < 2:
        return await m.reply_text("Usage: /joinfed <federation_id>")
    fed = await federations.find_one({"_id": m.command[1]})
    if not fed:
        return await m.reply_text("Federation not found.")
    result = await federations.update_one({"_id": fed["_id"], "chats": {"$ne": m.chat.id}},
                                          {"$addToSet": {"chats": m.chat.id}})
    await m.reply_text("Group connected." if result.modified_count else "Group is already connected.")


@aera.on_message(filters.command("leavefed") & filters.group)
async def leavefed(_, m):
    if not m.from_user or not await is_owner(m.chat.id, m.from_user.id):
        return await m.reply_text("Only the group owner can disconnect this group.")
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    await federations.update_one({"_id": fed["_id"]}, {"$pull": {"chats": m.chat.id}})
    remaining = await federations.find_one({"_id": fed["_id"]})
    if not remaining or not remaining.get("chats"):
        await federations.delete_one({"_id": fed["_id"]})
        await federation_bans.delete_many({"fed_id": fed["_id"]})
    await m.reply_text("This group left the federation.")


@aera.on_message(filters.command("fedinfo") & filters.group)
async def fedinfo(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    count = await federation_bans.count_documents({"fed_id": fed["_id"]})
    await m.reply_text(f"<b>{fed['name']}</b>\nID: <code>{fed['_id']}</code>\n"
                       f"Groups: {len(fed.get('chats', []))}\nAdmins: {len(fed.get('admins', []))}\n"
                       f"Federation bans: {count}")


@aera.on_message(filters.command("fedtransfer") & filters.group)
async def fedtransfer(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    if not m.from_user or m.from_user.id != fed["owner_id"]:
        return await m.reply_text("Only the current federation creator can transfer ownership.")
    uid = await target_id(m)
    if not uid or uid == fed["owner_id"]:
        return await m.reply_text("Reply to a new owner or use /fedtransfer <user_id>.")
    verified_owner = False
    for chat_id in fed.get("chats", []):
        if await is_owner(chat_id, uid):
            verified_owner = True
            break
    if not verified_owner:
        return await m.reply_text("The new owner must be the current owner of at least one connected federation group.")
    await federations.update_one(
        {"_id": fed["_id"]},
        {"$set": {"owner_id": uid}, "$addToSet": {"admins": uid}},
    )
    await m.reply_text(
        f"Federation ownership transferred to <code>{uid}</code>. "
        "The previous owner can be removed from federation admins with /feddemote."
    )


@aera.on_message(filters.command("fedpromote") & filters.group)
async def fedpromote(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    if not m.from_user or m.from_user.id != fed["owner_id"]:
        return await m.reply_text("Only the federation creator can manage federation admins.")
    uid = await target_id(m)
    if not uid:
        return await m.reply_text("Reply to a user or use /fedpromote <user_id>.")
    await federations.update_one({"_id": fed["_id"]}, {"$addToSet": {"admins": uid}})
    await m.reply_text(f"Federation admin added: <code>{uid}</code>")


@aera.on_message(filters.command("feddemote") & filters.group)
async def feddemote(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    if not m.from_user or m.from_user.id != fed["owner_id"]:
        return await m.reply_text("Only the federation creator can manage federation admins.")
    uid = await target_id(m)
    if not uid:
        return await m.reply_text("Reply to a user or use /feddemote <user_id>.")
    if uid == fed["owner_id"]:
        return await m.reply_text("The federation creator cannot be demoted.")
    await federations.update_one({"_id": fed["_id"]}, {"$pull": {"admins": uid}})
    await m.reply_text(f"Federation admin removed: <code>{uid}</code>")


@aera.on_message(filters.command("fedban") & filters.group)
async def fedban(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    if not await fed_admin(m, fed):
        return
    uid = await target_id(m)
    if not uid:
        return await m.reply_text("Reply to a user or use /fedban <user_id> [reason].")
    if uid in fed.get("admins", []):
        return await m.reply_text("Federation admins cannot be federation-banned.")
    reason_parts = m.command[1:] if m.reply_to_message and m.reply_to_message.from_user else m.command[2:]
    reason = " ".join(reason_parts).strip()[:500] or "No reason provided"
    await federation_bans.update_one({"fed_id": fed["_id"], "user_id": uid},
        {"$set": {"reason": reason, "by": m.from_user.id, "created_at": now()}}, upsert=True)
    applied = 0
    for chat_id in fed.get("chats", []):
        person = await member(chat_id, uid)
        if not person or person.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR):
            continue
        if not await bot_can_restrict(chat_id):
            continue
        try:
            await aera.ban_chat_member(chat_id, uid)
            applied += 1
        except RPCError:
            continue
    await m.reply_text(f"Federation ban saved. Applied in {applied} connected group(s).")


@aera.on_message(filters.command("fedunban") & filters.group)
async def fedunban(_, m):
    fed = await current_fed(m.chat.id)
    if not fed:
        return await m.reply_text("This group is not in a federation.")
    if not await fed_admin(m, fed):
        return
    uid = await target_id(m)
    if not uid:
        return await m.reply_text("Usage: /fedunban <user_id>")
    result = await federation_bans.delete_one({"fed_id": fed["_id"], "user_id": uid})
    if not result.deleted_count:
        return await m.reply_text("User is not federation-banned.")
    # Do not automatically unban in connected groups: a local group admin
    # may have imposed an independent ban before the federation ban.
    await m.reply_text("Federation ban record removed. Any local group bans were left unchanged.")


@aera.on_message(filters.group & ~filters.service, group=-3)
async def enforce_fedban(_, m):
    if not m.from_user or m.from_user.is_bot:
        return
    fed = await current_fed(m.chat.id)
    if not fed or m.from_user.id in fed.get("admins", []):
        return
    ban = await federation_bans.find_one({"fed_id": fed["_id"], "user_id": m.from_user.id})
    if not ban:
        return
    local_member = await member(m.chat.id, m.from_user.id)
    if not local_member or local_member.status in (
        ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR
    ):
        return
    if await bot_can_restrict(m.chat.id):
        try:
            await aera.ban_chat_member(m.chat.id, m.from_user.id)
        except RPCError:
            pass
    raise StopPropagation
