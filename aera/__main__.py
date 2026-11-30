import asyncio
import importlib

from pyrogram import idle

from aera import LOGGER, aera
from aera.modules import ALL_MODULES
from aera.database.aera import initialize_database


async def anony_boot():
    try:
        await aera.start()
    except Exception:
        LOGGER.exception("Telegram client startup failed")
        raise

    await initialize_database()
    LOGGER.info("MongoDB feature collections and indexes are ready.")

    for module_name in ALL_MODULES:
        try:
            importlib.import_module(f"aera.modules.{module_name}")
            LOGGER.info("Loaded module: %s", module_name)
        except Exception:
            LOGGER.exception("Failed to load module: %s", module_name)
            await aera.stop()
            raise

    LOGGER.info("@%s Started.", aera.username)
    await idle()


if __name__ == "__main__":
    try:
        asyncio.run(anony_boot())
    except KeyboardInterrupt:
        LOGGER.info("Stopping aera Bot...")
