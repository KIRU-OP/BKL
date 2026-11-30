"""Live configuration, MongoDB, Telegram login, and module-loader smoke test.

Run with: python -m aera.diagnostics
This does not start polling or modify chat content. It verifies required
configuration, MongoDB connectivity/indexes, bot authentication, and imports
the same reviewed module set used by the normal startup path.
"""
import importlib

from aera import LOGGER, aera, mongo
from aera.database.aera import initialize_database
from aera.modules import ALL_MODULES
from aera.startup_checks import missing_required_settings, verify_mongo_connection
import config


async def diagnostics():
    missing = missing_required_settings(config)
    if missing:
        raise RuntimeError(
            "Missing required configuration: " + ", ".join(missing)
            + ". Set these values in the private .env file."
        )

    started = False
    try:
        await verify_mongo_connection(mongo)
        LOGGER.info("PASS: MongoDB connection")

        await aera.start()
        started = True
        LOGGER.info("PASS: Telegram bot authentication (@%s)", aera.username)

        await initialize_database()
        LOGGER.info("PASS: MongoDB collections and indexes")

        for module_name in ALL_MODULES:
            importlib.import_module(f"aera.modules.{module_name}")
        LOGGER.info("PASS: imported %d active modules", len(ALL_MODULES))
        print(
            f"Aera diagnostics passed: Telegram=@{aera.username}; "
            f"modules={len(ALL_MODULES)}; MongoDB=connected."
        )
    finally:
        if started and aera.is_connected:
            await aera.stop()
        mongo.close()


if __name__ == "__main__":
    aera.run(diagnostics())
