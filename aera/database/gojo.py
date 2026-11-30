"""Central MongoDB collections and indexes for GojoRobot-style Aera features.

All feature modules share this registry so collection names and indexes stay
consistent. Uses the existing Motor database configured by aera/__init__.py.
"""
from aera import db

# Group moderation and configuration
afk = db.gojo_afk
antiflood_settings = db.gojo_antiflood_settings
antiflood_events = db.gojo_antiflood_events
warnings = db.gojo_warns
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


async def initialize_database():
    """Create indexes idempotently before handlers start accepting updates."""
    indexes = (
        (afk, [("_id", 1)], True),
        (antiflood_settings, [("_id", 1)], True),
        (antiflood_events, [("chat_id", 1), ("user_id", 1)], True),
        (warnings, [("chat_id", 1), ("user_id", 1)], True),
        (welcome, [("_id", 1)], True),
        (notes, [("chat_id", 1), ("name", 1)], True),
        (group_settings, [("_id", 1)], True),
        (custom_filters, [("chat_id", 1), ("keyword", 1)], True),
        (blacklist, [("chat_id", 1), ("kind", 1), ("value", 1)], True),
        (approvals, [("chat_id", 1), ("user_id", 1)], True),
        (ai_chats, [("_id", 1)], True),
        (reports, [("chat_id", 1), ("created_at", -1)], False),
        (user_profiles, [("_id", 1)], True),
        (action_logs, [("chat_id", 1), ("created_at", -1)], False),
        (speech_logs, [("user_id", 1), ("created_at", -1)], False),
        (utility_logs, [("user_id", 1), ("created_at", -1)], False),
    )
    for collection, keys, unique in indexes:
        await collection.create_index(keys, unique=unique)
