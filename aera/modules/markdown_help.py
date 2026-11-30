"""Markdown formatting help adapted from GojoRobot for Aera.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""


from pyrogram import filters
from pyrogram.enums import ChatType
from pyrogram.types import Message

from aera import aera


MARKDOWN_HELP = """
<b>Telegram message formatting</b>

<b>Bold:</b> <code>*bold text*</code>
<i>Italic:</i> <code>_italic text_</code>
<code>Inline code:</code> <code>`code`</code>
<pre>Code block:</pre> <code>```python
print("Hello, Aera!")
```</code>
<b>Links:</b> <code>[OpenAI](https://openai.com)</code>

Formatting support depends on the message parse mode used by the bot.
"""


@aera.on_message(filters.command("markdownhelp"))
async def markdown_help(_, message: Message):
    if message.chat.type != ChatType.PRIVATE:
        bot = await aera.get_me()
        return await message.reply_text(
            "Open my private chat to view formatting help.",
            reply_markup=None,
        )
    await message.reply_text(MARKDOWN_HELP, disable_web_page_preview=True)


__all__ = ["markdown_help"]
