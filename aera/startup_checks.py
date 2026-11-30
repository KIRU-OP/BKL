"""Pure startup validation helpers, kept separate for isolated tests."""


REQUIRED_SETTINGS = ("API_ID", "API_HASH", "BOT_TOKEN", "OWNER_ID", "MONGO_URL")


def missing_required_settings(config):
    return [name for name in REQUIRED_SETTINGS if not getattr(config, name, None)]


async def verify_mongo_connection(mongo_client):
    try:
        await mongo_client.admin.command("ping")
    except Exception as exc:
        raise RuntimeError(
            "MongoDB is unavailable. Check MONGO_URL and Atlas network access."
        ) from exc


def bounded_int_setting(value, default, minimum, maximum):
    """Parse and clamp an optional integer environment setting."""
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return max(minimum, min(parsed, maximum))
