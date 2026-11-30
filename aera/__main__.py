import importlib

from pyrogram import idle

import config
from aera import LOGGER, aera, mongo
from aera.modules import ALL_MODULES
from aera.database.aera import initialize_database


def validate_startup_config():
    """Fail early with a safe list of missing required settings."""
    missing = []
    if not config.API_ID:
        missing.append("API_ID")
    if not config.API_HASH:
        missing.append("API_HASH")
    if not config.BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not config.OWNER_ID:
        missing.append("OWNER_ID")
    if not config.MONGO_URL:
        missing.append("MONGO_URL")
    if missing:
        raise RuntimeError(
            "Missing required configuration: " + ", ".join(missing)
            + ". Set these values in the private .env file."
        )


async def anony_boot():
    validate_startup_config()
    try:
        # Verify MongoDB before starting Telegram so a database outage cannot
        # leave a partially started bot with handlers unavailable.
        await mongo.admin.command("ping")
        LOGGER.info("MongoDB connection verified.")
    except Exception as exc:
        LOGGER.exception("MongoDB startup check failed.")
        raise RuntimeError(
            "MongoDB is unavailable. Check MONGO_URL and Atlas network access."
        ) from exc

    await aera.start()
    try:
        await initialize_database()
        LOGGER.info("MongoDB feature collections and indexes are ready.")

        for module_name in ALL_MODULES:
            try:
                importlib.import_module(f"aera.modules.{module_name}")
                LOGGER.info("Loaded module: %s", module_name)
            except Exception:
                LOGGER.exception("Failed to load module: %s", module_name)
                raise

        LOGGER.info("@%s Started.", aera.username)
        await idle()
    finally:
        # Stop the client on the same event loop used by Pyrogram.
        if aera.is_connected:
            await aera.stop()


if __name__ == "__main__":
    try:
        # Pyrogram owns the event loop attached to its Client instance.
        aera.run(anony_boot())
    except KeyboardInterrupt:
        LOGGER.info("Stopping Aera Bot...")
