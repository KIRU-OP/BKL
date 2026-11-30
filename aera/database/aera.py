"""Central MongoDB collections and indexes for Aera feature collections.

MongoDB creates the unique _id index automatically for every collection.
Do not request a second _id index with unique=True; Atlas rejects that
index specification. This module only creates the additional compound
indexes used by Aera features.
"""
from aera import db

# Group moderation and configuration
afk = db.gojo_afk
antiflood_settings = db.gojo_antiflood_settings
antiflood_events = db.gojo_antiflood_events
warnings = db.gojo_warns
warn_filters = db.aera_warn_filters
warn_filter_cooldowns = db.aera_warn_filter_cooldowns
welcome = db.gojo_welcome
notes = db.gojo_notes
group_settings = db.gojo_group_settings
custom_filters = db.gojo_custom_filters
blacklist = db.gojo_blacklist
approvals = db.gojo_approvals

# Bot-wide features and audit/history
ai_chats = db.ai_chats
reports = db.gojo_reports
user_profiles = db.gojo_user_profiles
action_logs = db.gojo_action_logs
speech_logs = db.gojo_speech_logs
utility_logs = db.gojo_utility_logs
karma = db.aera_karma
karma_votes = db.aera_karma_votes
blacklisted_stickers = db.aera_blacklisted_stickers
global_bans = db.aera_global_bans
federations = db.aera_federations
federation_bans = db.aera_federation_bans
connections = db.aera_connections
connection_history = db.aera_connection_history
ignored_users = db.aera_ignored_users
global_cleaner = db.aera_global_cleaner
report_user_settings = db.aera_report_user_settings
report_chat_settings = db.aera_report_chat_settings


async def initialize_database():
    """Create additional indexes idempotently before handlers accept updates."""
    indexes = (
        (antiflood_events, [("chat_id", 1), ("user_id", 1)], True),
        (warnings, [("chat_id", 1), ("user_id", 1)], True),
        (warn_filters, [("chat_id", 1), ("trigger", 1)], True),
        (warn_filter_cooldowns, [("chat_id", 1), ("user_id", 1)], True),
        (notes, [("chat_id", 1), ("name", 1)], True),
        (custom_filters, [("chat_id", 1), ("keyword", 1)], True),
        (blacklist, [("chat_id", 1), ("kind", 1), ("value", 1)], True),
        (approvals, [("chat_id", 1), ("user_id", 1)], True),
        (reports, [("chat_id", 1), ("created_at", -1)], False),
        (action_logs, [("chat_id", 1), ("created_at", -1)], False),
        (speech_logs, [("user_id", 1), ("created_at", -1)], False),
        (utility_logs, [("user_id", 1), ("created_at", -1)], False),
        (karma, [("chat_id", 1), ("user_id", 1)], True),
        (karma_votes, [("chat_id", 1), ("voter_id", 1), ("target_id", 1)], True),
        (blacklisted_stickers, [("chat_id", 1), ("file_unique_id", 1)], True),
        (global_bans, [("created_at", -1)], False),
        (federations, [("chats", 1)], True),
        (federation_bans, [("fed_id", 1), ("user_id", 1)], True),
        (connections, [("user_id", 1)], True),
        (connection_history, [("user_id", 1), ("connected_at", -1)], False),
        (ignored_users, [("created_at", -1)], False),
        (global_cleaner, [("updated_at", -1)], False),
        (report_user_settings, [("user_id", 1)], True),
        (report_chat_settings, [("chat_id", 1)], True),
    )
    for collection, keys, unique in indexes:
        await collection.create_index(keys, unique=unique)
