"""Markdown formatting help adapted from GojoRobot for Aera.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""


from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.enums import ChatType
from pyrogram.types import Message

from aera import aera


MARKDOWN_HELP = """
<b>Telegram message formatting</b>

<b>Bold:</b> <code>*bold text*</code>
<i>Italic:</i> <code>_italic text_</code>
<code>Inline code:</code> <code>`code`</code>
<b>Code block:</b>
<pre>print("Hello, Aera!")</pre>
<b>Links:</b> <code>[OpenAI](https://openai.com)</code>

Formatting support depends on the message parse mode used by the bot.
"""


@aera.on_message(filters.command("markdownhelp"))
async def markdown_help(_, message: Message):
    if message.chat.type != ChatType.PRIVATE:
        return await message.reply_text("Open my private chat to view formatting help.")
    await message.reply_text(MARKDOWN_HELP, parse_mode=ParseMode.HTML, disable_web_page_preview=True)


__all__ = ["markdown_help"]
