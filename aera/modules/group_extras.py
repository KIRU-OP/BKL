"""GojoRobot-inspired group tools, adapted for BKL/Aera (Pyrogram 2.x + Motor)."""
import re
from datetime import datetime, timezone
from urllib.parse import urlparse
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus, ChatMembersFilter, ParseMode
from pyrogram.errors import RPCError
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aera import aera
from aera.database.aera import (
    group_settings as settings,
    custom_filters as filters_store,
    blacklist as blacklist_store,
    approvals as approval_store,
    reports as reports_store,
    user_profiles as user_profiles_store,
    action_logs as action_logs_store,
    report_user_settings,
    report_chat_settings,
)

async def is_admin(chat_id, user_id):
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        return False

async def group_reports_enabled(chat_id):
    doc = await report_chat_settings.find_one({"chat_id": chat_id}) or {}
    return bool(doc.get("should_report", True))


async def admin_wants_reports(user_id):
    doc = await report_user_settings.find_one({"user_id": user_id}) or {}
    return bool(doc.get("should_report", True))


async def is_approved(chat_id, user_id):
    return bool(await approval_store.find_one({"chat_id": chat_id, "user_id": user_id}))


async def require_admin(m):
    if not m.from_user or not await is_admin(m.chat.id, m.from_user.id):
        await m.reply_text("Only group admins can use this command.")
        return False
    return True

async def admin_or_unverified(chat_id, user_id):
    try:
        member = await aera.get_chat_member(chat_id, user_id)
        return member.status in (ChatMemberStatus.OWNER, ChatMemberStatus.ADMINISTRATOR)
    except RPCError:
        # Do not enforce automated restrictions when admin status is unknown.
        return True


async def bot_can_delete(chat_id):
    try:
        bot_member = await aera.get_chat_member(chat_id, aera.me.id)
        if bot_member.status == ChatMemberStatus.OWNER:
            return True
        privileges = getattr(bot_member, "privileges", None)
        return bool(privileges and privileges.can_delete_messages)
    except RPCError:
        return False

async def target_user(m):
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user
    if len(m.command) > 1:
        try: return await aera.get_users(m.command[1])
        except RPCError: return None
    return None

@aera.on_message(filters.command("lock") & filters.group)
async def lock_cmd(_, m):
    if not await require_admin(m): return
    kind = m.command[1].lower() if len(m.command) > 1 else "messages"
    if kind not in ("messages", "media", "stickers", "links"):
        return await m.reply_text("Usage: /lock messages|media|stickers|links")
    await settings.update_one({"_id": m.chat.id}, {"$addToSet": {"locks": kind}}, upsert=True)
    await m.reply_text(f"Locked: {kind}")

@aera.on_message(filters.command("locks") & filters.group)
async def list_locks(_, m):
    if not await require_admin(m): return
    doc = await settings.find_one({"_id": m.chat.id}) or {}
    active = sorted(set(doc.get("locks", [])))
    await m.reply_text(
        "Active group locks:\\n" + ("\\n".join(f"• {name}" for name in active) if active else "None")
    )


@aera.on_message(filters.command("unlock") & filters.group)
async def unlock_cmd(_, m):
    if not await require_admin(m): return
    kind = m.command[1].lower() if len(m.command) > 1 else "messages"
    if kind not in ("messages", "media", "stickers", "links"):
        return await m.reply_text("Usage: /unlock messages|media|stickers|links")
    await settings.update_one({"_id": m.chat.id}, {"$pull": {"locks": kind}}, upsert=True)
    await m.reply_text(f"Unlocked: {kind}")

@aera.on_message(filters.group & ~filters.service, group=3)
async def enforce_locks(_, m):
    if not m.from_user or await admin_or_unverified(m.chat.id, m.from_user.id): return
    if await is_approved(m.chat.id, m.from_user.id): return
    locks = set((await settings.find_one({"_id": m.chat.id}) or {}).get("locks", []))
    body = m.text or m.caption or ""
    blocked = (("messages" in locks)
        or ("media" in locks and bool(m.media))
        or ("stickers" in locks and bool(m.sticker or m.animation))
        or ("links" in locks and bool(re.search(r"(https?://|www\.|t\.me/)", body, re.I))))
    if blocked and await bot_can_delete(m.chat.id):
        try: await m.delete()
        except RPCError: pass

MAX_CUSTOM_FILTERS = 100
MAX_FILTER_KEYWORD_LENGTH = 64
MAX_FILTER_TEXT_LENGTH = 1000


def _filter_media(source):
    if not source:
        return None, None
    for kind in ("photo", "animation", "video", "document", "audio", "voice", "video_note", "sticker"):
        media = getattr(source, kind, None)
        if media:
            return kind, media.file_id
    return None, None


def _filter_buttons(source):
    markup = getattr(source, "reply_markup", None) if source else None
    if not markup or not getattr(markup, "inline_keyboard", None):
        return []
    rows = []
    for row in markup.inline_keyboard[:8]:
        saved = []
        for button in row[:8]:
            url = getattr(button, "url", None)
            if url and urlparse(url).scheme in ("http", "https"):
                saved.append({"text": str(button.text or "Open")[:64], "url": url[:256]})
        if saved:
            rows.append(saved)
    return rows


def _filter_keyboard(rows):
    keyboard = []
    for row in (rows or [])[:8]:
        buttons = [
            InlineKeyboardButton(text=item["text"], url=item["url"])
            for item in row[:8]
            if item.get("text") and item.get("url")
            and urlparse(item["url"]).scheme in ("http", "https")
        ]
        if buttons:
            keyboard.append(buttons)
    return InlineKeyboardMarkup(keyboard) if keyboard else None


@aera.on_message(filters.command("filter") & filters.group)
async def add_filter(_, m):
    if not await require_admin(m): return
    if len(m.command) < 2 or not m.reply_to_message:
        return await m.reply_text("Reply to text or media: /filter keyword")
    key = " ".join(m.command[1:]).lower().strip()
    if not key or len(key) > MAX_FILTER_KEYWORD_LENGTH or key.startswith("/"):
        return await m.reply_text(
            f"Keyword must be 1–{MAX_FILTER_KEYWORD_LENGTH} characters and cannot start with /."
        )
    source = m.reply_to_message
    answer = (source.text or source.caption or "").strip()
    if len(answer) > MAX_FILTER_TEXT_LENGTH:
        return await m.reply_text(f"Filter text must be {MAX_FILTER_TEXT_LENGTH} characters or fewer.")
    kind, file_id = _filter_media(source)
    if not answer and not file_id:
        return await m.reply_text("The replied message must contain text or supported media.")
    doc_key = {"chat_id": m.chat.id, "keyword": key}
    exists = await filters_store.find_one(doc_key, {"_id": 1})
    if not exists:
        count = await filters_store.count_documents({"chat_id": m.chat.id})
        if count >= MAX_CUSTOM_FILTERS:
            return await m.reply_text(f"This group can have at most {MAX_CUSTOM_FILTERS} custom filters.")
    await filters_store.update_one(
        doc_key,
        {"$set": {
            "answer": answer,
            "media_kind": kind,
            "file_id": file_id,
            "buttons": _filter_buttons(source),
        }},
        upsert=True,
    )
    await m.reply_text(f"Filter saved: {key}")


@aera.on_message(filters.command("stop") & filters.group)
async def remove_filter(_, m):
    if not await require_admin(m): return
    if len(m.command) < 2: return await m.reply_text("Usage: /stop keyword")
    key = " ".join(m.command[1:]).lower().strip()
    result = await filters_store.delete_one({"chat_id": m.chat.id, "keyword": key})
    await m.reply_text("Filter removed." if result.deleted_count else "Filter not found.")


@aera.on_message(filters.command("filters") & filters.group)
async def list_filters(_, m):
    if not await require_admin(m): return
    entries = []
    async for item in filters_store.find({"chat_id": m.chat.id}).sort("keyword", 1).limit(100):
        entries.append(f"• {item.get('keyword', '')}")
    await m.reply_text("Custom filters:\n" + ("\n".join(entries) if entries else "None"))


async def _send_filter_reply(message, item):
    keyboard = _filter_keyboard(item.get("buttons", []))
    kind = item.get("media_kind")
    file_id = item.get("file_id")
    senders = {
        "photo": aera.send_photo,
        "animation": aera.send_animation,
        "video": aera.send_video,
        "document": aera.send_document,
        "audio": aera.send_audio,
        "voice": aera.send_voice,
        "video_note": aera.send_video_note,
        "sticker": aera.send_sticker,
    }
    sender = senders.get(kind)
    if sender and file_id:
        kwargs = {"chat_id": message.chat.id, kind: file_id, "reply_to_message_id": message.id}
        if kind not in ("video_note", "sticker") and item.get("answer"):
            kwargs["caption"] = item["answer"]
            kwargs["parse_mode"] = ParseMode.DISABLED
        if keyboard:
            kwargs["reply_markup"] = keyboard
        await sender(**kwargs)
        if kind in ("video_note", "sticker") and item.get("answer"):
            await message.reply_text(
                item["answer"],
                parse_mode=ParseMode.DISABLED,
                disable_web_page_preview=True,
            )
        return
    if item.get("answer"):
        await message.reply_text(
            item["answer"],
            parse_mode=ParseMode.DISABLED,
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )


@aera.on_message(filters.group & filters.incoming & ~filters.service, group=5)
async def run_filters(_, m):
    if not m.from_user or m.from_user.is_bot:
        return
    body = m.text or m.caption or ""
    if not body or body.startswith("/"):
        return
    item = await filters_store.find_one(
        {"chat_id": m.chat.id, "keyword": body.lower().strip()}
    )
    if item:
        await _send_filter_reply(m, item)

MAX_BLACKLIST_ENTRIES = 100
MAX_BLACKLIST_WORD_LENGTH = 64


@aera.on_message(filters.command("blacklist") & filters.group)
async def blacklist_add(_, m):
    if not await require_admin(m): return
    if len(m.command) < 2 or m.command[1].lower() in ("list", "copy"):
        entries = []
        async for item in blacklist_store.find({"chat_id": m.chat.id}).sort("kind", 1).limit(100):
            entries.append(f"• {item.get('kind', 'entry')}: {item.get('value', '')}")
        return await m.reply_text(
            "Group blacklist:\\n" + ("\\n".join(entries) if entries else "No blacklist entries.")
        )
    kind = m.command[1].lower()
    if kind == "user":
        user = await target_user(m)
        if not user: return await m.reply_text("Reply to a user or provide their ID.")
        if await is_admin(m.chat.id, user.id): return await m.reply_text("Admins cannot be blacklisted.")
        value = str(user.id)
    elif kind == "word":
        if len(m.command) < 3: return await m.reply_text("Usage: /blacklist word <word>")
        value = " ".join(m.command[2:]).lower().strip()
    else: return await m.reply_text("Use user or word.")
    if kind == "word" and len(value) > MAX_BLACKLIST_WORD_LENGTH:
        return await m.reply_text(f"Blacklist words must be {MAX_BLACKLIST_WORD_LENGTH} characters or fewer.")
    key = {"chat_id": m.chat.id, "kind": kind, "value": value}
    exists = await blacklist_store.find_one(key, {"_id": 1})
    if not exists:
        count = await blacklist_store.count_documents({"chat_id": m.chat.id, "kind": kind})
        if count >= MAX_BLACKLIST_ENTRIES:
            return await m.reply_text(f"This group can have at most {MAX_BLACKLIST_ENTRIES} {kind} blacklist entries.")
    await blacklist_store.update_one(key,
        {"$set": {"by": m.from_user.id, "at": datetime.now(timezone.utc)}}, upsert=True)
    await m.reply_text(f"Blacklisted {kind}: {value}")

@aera.on_message(filters.command("unblacklist") & filters.group)
async def blacklist_remove(_, m):
    if not await require_admin(m): return
    if len(m.command) < 3: return await m.reply_text("Usage: /unblacklist user <id> OR /unblacklist word <word>")
    kind, value = m.command[1].lower(), " ".join(m.command[2:]).lower().strip()
    if kind not in ("user", "word"): return await m.reply_text("Use user or word.")
    result = await blacklist_store.delete_one({"chat_id": m.chat.id, "kind": kind, "value": value})
    await m.reply_text("Blacklist entry removed." if result.deleted_count else "Entry not found.")

@aera.on_message(filters.group, group=2)
async def enforce_blacklist(_, m):
    if not m.from_user or await admin_or_unverified(m.chat.id, m.from_user.id): return
    if await is_approved(m.chat.id, m.from_user.id): return
    user_entry = await blacklist_store.find_one({"chat_id": m.chat.id, "kind": "user", "value": str(m.from_user.id)})
    body = (m.text or m.caption or "").lower()
    word_entry = None
    if body:
        async for entry in blacklist_store.find({"chat_id": m.chat.id, "kind": "word"}).limit(100):
            if entry["value"] and entry["value"] in body:
                word_entry = entry
                break
    if (user_entry or word_entry) and await bot_can_delete(m.chat.id):
        try: await m.delete()
        except RPCError: pass

@aera.on_message(filters.command("approve") & filters.group)
async def approve_user(_, m):
    if not await require_admin(m): return
    user = await target_user(m)
    if not user: return await m.reply_text("Reply to a user or provide their ID.")
    if await is_admin(m.chat.id, user.id):
        return await m.reply_text("Group administrators are already exempt from automated restrictions.")
    await approval_store.update_one({"chat_id": m.chat.id, "user_id": user.id},
        {"$set": {"approved_by": m.from_user.id, "at": datetime.now(timezone.utc)}}, upsert=True)
    await m.reply_text(f"Approved {user.mention}.")

@aera.on_message(filters.command("unapprove") & filters.group)
async def unapprove_user(_, m):
    if not await require_admin(m): return
    user = await target_user(m)
    if not user: return await m.reply_text("Reply to a user or provide their ID.")
    await approval_store.delete_one({"chat_id": m.chat.id, "user_id": user.id})
    await m.reply_text(f"Approval removed for {user.mention}.")

@aera.on_message(filters.command("approval") & filters.group)
async def approval_status(_, m):
    if not await require_admin(m): return
    user = await target_user(m)
    if not user: return await m.reply_text("Reply to a user or use /approval user_id.")
    if await is_admin(m.chat.id, user.id):
        return await m.reply_text("This user is a group administrator and is already exempt.")
    status = await is_approved(m.chat.id, user.id)
    await m.reply_text(
        f"{user.mention} is approved; locks, blacklist and anti-flood are skipped."
        if status else f"{user.mention} is not approved and normal group restrictions apply."
    )


@aera.on_message(filters.command("approved") & filters.group)
async def approved_list(_, m):
    if not await require_admin(m): return
    docs = approval_store.find({"chat_id": m.chat.id}).limit(50)
    ids = [str(d["user_id"]) async for d in docs]
    await m.reply_text("Approved users:\n" + ("\n".join(ids) if ids else "None"))

@aera.on_message(filters.command("unapproveall") & filters.group)
async def unapprove_all(_, m):
    if not m.from_user:
        return await m.reply_text("Only the group owner can clear approvals.")
    try:
        member = await aera.get_chat_member(m.chat.id, m.from_user.id)
    except RPCError:
        return await m.reply_text("I couldn't verify the group owner's identity.")
    if member.status != ChatMemberStatus.OWNER:
        return await m.reply_text("Only the group owner can clear all approvals.")
    if len(m.command) < 2 or m.command[1].lower() != "confirm":
        count = await approval_store.count_documents({"chat_id": m.chat.id})
        return await m.reply_text(
            f"This will remove {count} approved-user entries. "
            "To confirm, send /unapproveall confirm."
        )
    result = await approval_store.delete_many({"chat_id": m.chat.id})
    await m.reply_text(f"Removed {result.deleted_count} approved-user entr(y/ies).")


@aera.on_message(filters.command("setrules") & filters.group)
async def set_rules(_, m):
    if not await require_admin(m): return
    rules = m.text.split(None, 1)[1].strip() if len(m.command) > 1 else ""
    if not rules: return await m.reply_text("Usage: /setrules Your group rules")
    await settings.update_one({"_id": m.chat.id}, {"$set": {"rules": rules[:4000]}}, upsert=True)
    await m.reply_text("Group rules saved.")

@aera.on_message(filters.command("clearrules") & filters.group)
async def clear_rules(_, m):
    if not await require_admin(m): return
    await settings.update_one(
        {"_id": m.chat.id},
        {"$set": {"rules": ""}},
        upsert=True,
    )
    await m.reply_text("Group rules cleared.")


@aera.on_message(filters.command("rules") & filters.group)
async def get_rules(_, m):
    doc = await settings.find_one({"_id": m.chat.id}) or {}
    await m.reply_text(doc.get("rules", "No group rules have been set."))

@aera.on_message(filters.command("report") & filters.group)
async def report_user(_, m):
    if not m.from_user:
        return await m.reply_text("A Telegram user account is required to submit a report.")
    if not await group_reports_enabled(m.chat.id):
        return await m.reply_text("Reporting is disabled in this group.")
    if not m.reply_to_message or not m.reply_to_message.from_user:
        return await m.reply_text("Reply to the message to report: /report reason")
    reason = " ".join(m.command[1:]).strip()
    if not reason:
        return await m.reply_text("Please include a reason: /report reason")
    reported = m.reply_to_message.from_user
    if reported.id == m.from_user.id:
        return await m.reply_text("You cannot report your own message.")
    if reported.id == aera.me.id:
        return await m.reply_text("The bot itself cannot be reported.")
    sent = 0
    async for admin in aera.get_chat_members(m.chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
        if admin.user.is_bot or not await admin_wants_reports(admin.user.id): continue
        try:
            await aera.send_message(admin.user.id,
                f"Report in {m.chat.title or m.chat.id}\nReporter: {m.from_user.mention}\n"
                f"Reported: {reported.mention}\nReason: {reason[:500]}")
            sent += 1
        except RPCError: pass
    await reports_store.insert_one({
        "chat_id": m.chat.id,
        "chat_title": m.chat.title or "",
        "reporter_id": m.from_user.id if m.from_user else 0,
        "reported_user_id": reported.id,
        "reported_message_id": m.reply_to_message.id,
        "reason": reason[:500],
        "admins_notified": sent,
        "created_at": datetime.now(timezone.utc),
    })
    await m.reply_text("Report saved and sent to group admins." if sent else "Report saved; no admin could be notified privately.")

@aera.on_message(filters.command(["info", "userinfo"]))
async def user_info(_, m):
    user = await target_user(m) if len(m.command) > 1 or m.reply_to_message else m.from_user
    if not user: return await m.reply_text("Reply to a user or use /info <user_id>.")
    username = f"@{user.username}" if user.username else "None"
    await user_profiles_store.update_one(
        {"_id": user.id},
        {"$set": {"user_id": user.id, "first_name": user.first_name or "",
                  "last_name": user.last_name or "", "username": user.username,
                  "last_seen_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    await m.reply_text(f"User: {user.mention}\nID: {user.id}\nUsername: {username}")

__all__ = ["lock_cmd", "unlock_cmd", "list_locks", "add_filter", "remove_filter", "blacklist_add",
"blacklist_remove", "approve_user", "unapprove_user", "approved_list", "approval_status", "unapprove_all", "is_approved", "set_rules",
"get_rules", "report_user", "user_info"]
