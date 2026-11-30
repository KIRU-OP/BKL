"""MongoDB-backed, one-vote-per-user karma for each group member."""
import re
from datetime import datetime, timezone
from pyrogram import filters
from pyrogram.errors import RPCError
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from aera import aera
from aera.database.aera import karma as karma_store, karma_votes

UPVOTE = r"^(?:\+|\+\+|\+1|thx|tnx|ty|thank you|thanks|thanx|cool|good|👍)$"
DOWNVOTE = r"^(?:-|--|-1|👎)$"

async def _apply_vote(message, value):
    if not message.from_user or not message.reply_to_message or not message.reply_to_message.from_user:
        return
    voter = message.from_user
    target = message.reply_to_message.from_user
    if voter.id == target.id or target.is_bot:
        return
    key = {"chat_id": message.chat.id, "voter_id": voter.id, "target_id": target.id}
    update = {"$set": {"vote": value, "updated_at": datetime.now(timezone.utc)}}
    try:
        previous = await karma_votes.find_one_and_update(
            key, update, upsert=True, return_document=ReturnDocument.BEFORE
        )
    except DuplicateKeyError:
        # Concurrent first votes can race on the unique voter/target index.
        # Retry as an update after the winning insert has completed.
        previous = await karma_votes.find_one_and_update(
            key, update, upsert=False, return_document=ReturnDocument.BEFORE
        )
    previous_vote = int(previous.get("vote", 0)) if previous else 0
    delta = value - previous_vote
    if delta == 0:
        return await message.reply_text("Your vote is already recorded.")
    await karma_store.update_one(
        {"chat_id": message.chat.id, "user_id": target.id},
        {"$inc": {"points": delta}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    current = await karma_store.find_one({"chat_id": message.chat.id, "user_id": target.id})
    points = int((current or {}).get("points", 0))
    action = "increased" if delta > 0 else "decreased"
    await message.reply_text(f"Karma {action} for {target.mention}. Total: {points}")

@aera.on_message(filters.group & filters.text & filters.reply & filters.incoming & filters.regex(UPVOTE, flags=re.I))
async def upvote(_, message):
    await _apply_vote(message, 1)

@aera.on_message(filters.group & filters.text & filters.reply & filters.incoming & filters.regex(DOWNVOTE, flags=re.I))
async def downvote(_, message):
    await _apply_vote(message, -1)

@aera.on_message(filters.command("karma") & filters.group)
async def karma_command(_, message):
    if message.reply_to_message and message.reply_to_message.from_user:
        target = message.reply_to_message.from_user
        record = await karma_store.find_one({"chat_id": message.chat.id, "user_id": target.id}) or {}
        points = int(record.get("points", 0))
        return await message.reply_text(f"{target.mention} has {points} karma point(s).")
    cursor = karma_store.find({"chat_id": message.chat.id}).sort("points", -1).limit(10)
    lines = []
    async for record in cursor:
        user_id = int(record.get("user_id", 0))
        points = int(record.get("points", 0))
        try:
            user = await aera.get_users(user_id)
            lines.append(f"{user.first_name}: {points}")
        except RPCError:
            lines.append(f"User {user_id}: {points}")
    await message.reply_text("Karma leaderboard:\n" + ("\n".join(lines) if lines else "No karma points yet."))

__all__ = ["upvote", "downvote", "karma_command"]