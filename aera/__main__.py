import importlib

from pyrogram import idle

from aera import LOGGER, aera
from aera.modules import ALL_MODULES
from aera.database.aera import initialize_database


async def anony_boot():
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
