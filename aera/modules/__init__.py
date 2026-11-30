import glob
import os
from os.path import basename, dirname, isfile

# Use the MongoDB-backed chatbot implementation only.
# Loading chatbot.py and chatbot_mongo.py together registers duplicate
# handlers for the same commands and messages. The legacy JSON module is
# intentionally excluded; chatbot_mongo.py is the canonical implementation.
#
# The legacy eval module exposes arbitrary Python execution and shell commands
# through Telegram messages. Keep it disabled rather than loading a remote
# command-execution surface into the bot.
_DISABLED_MODULES = {"chatbot", "eval"}


def __list_all_modules():
    mod_paths = glob.glob(os.path.join(dirname(__file__), "*.py"))

    all_modules = [
        basename(path)[:-3]
        for path in mod_paths
        if isfile(path)
        and path.endswith(".py")
        and not path.endswith("__init__.py")
        and basename(path)[:-3] not in _DISABLED_MODULES
    ]

    return sorted(all_modules)


ALL_MODULES = __list_all_modules()
__all__ = ALL_MODULES + ["ALL_MODULES"]
