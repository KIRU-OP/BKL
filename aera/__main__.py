import importlib

from pyrogram import idle

import config
from aera import LOGGER, aera, mongo
from aera.modules import ALL_MODULES
from aera.database.aera import initialize_database
from aera.startup_checks import missing_required_settings, verify_mongo_connection


def validate_startup_config():
    """Fail early with a safe list of missing required settings."""
    missing = missing_required_settings(config)
    if missing:
        raise RuntimeError(
            "Missing required configuration: " + ", ".join(missing)
            + ". Set these values in the private .env file."
        )


async def anony_boot():
    validate_startup_config()
    # Verify MongoDB before starting Telegram so a database outage cannot
    # leave a partially started bot with handlers unavailable.
    try:
        await verify_mongo_connection(mongo)
        LOGGER.info("MongoDB connection verified.")
    except RuntimeError:
        LOGGER.exception("MongoDB startup check failed.")
        raise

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
