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
    """Parse an optional integer setting and clamp it to inclusive bounds.

    Invalid or empty values use the clamped default. Bounds and the default
    must be integers so configuration mistakes fail clearly instead of
    producing a confusing TypeError during startup.
    """
    for name, number in (
        ("default", default),
        ("minimum", minimum),
        ("maximum", maximum),
    ):
        if isinstance(number, bool) or not isinstance(number, int):
            raise TypeError(f"{name} must be an integer")

    if minimum > maximum:
        raise ValueError("minimum cannot be greater than maximum")

    fallback = max(minimum, min(default, maximum))

    try:
        # Parse text strictly: values such as "2.5" must not be truncated.
        parsed = int(str(value).strip(), 10)
    except (TypeError, ValueError, OverflowError):
        parsed = fallback

    return max(minimum, min(parsed, maximum))
