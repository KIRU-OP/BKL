"""Safe text-only fun commands adapted from GojoRobot.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
Violent slap/sanitize actions and media-ID dependencies are intentionally omitted.
"""
import html
import random

from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


DECISIONS = ("Yes.", "No.", "Maybe.", "Ask again later.", "The answer is unclear.")
EIGHT_BALL = (
    "It is certain.", "Without a doubt.", "Most likely.", "Outlook is good.",
    "Reply hazy, try again.", "Cannot predict that right now.",
    "Don't count on it.", "Very unlikely.",
)
TABLES = ("(╯°□°）╯︵ ┻━┻", "┬─┬ノ( º _ ºノ)", "┬─┬ノ(ಠ_ಠノ)")
RUN_LINES = (
    "Quick, let's go! ᕕ( ᐛ )ᕗ",
    "Mission accepted. Moving out!",
    "You won't catch me! ε=ε=ε=┌(;￣▽￣)┘",
    "Aera activated turbo mode.",
)
FACES = (
    "(•‿•)", "(¬‿¬)", "(＾▽＾)", "(ಠ_ಠ)", "(・_・;)", "(ᵔᴥᵔ)",
    "(｡◕‿◕｡)", "(ง'̀-'́)ง", "(⌐■_■)", "(づ｡◕‿‿◕｡)づ",
)
WEeb_SOURCE = "abcdefghijklmnopqrstuvwxyz"
WEEB_TARGET = "卂乃匚刀乇下厶卄工丁长乚从𠘨口尸㔿尺丂丅凵リ山乂丫乙"
WEEB_MAP = str.maketrans(WEeb_SOURCE, WEEB_TARGET)


@aera.on_message(filters.command("roll"))
async def roll_dice(_, message: Message):
    await message.reply_text(f"🎲 You rolled: {random.randint(1, 6)}")


@aera.on_message(filters.command(["toss", "coin"]))
async def toss_coin(_, message: Message):
    await message.reply_text(f"🪙 {random.choice(('Heads', 'Tails'))}!")


@aera.on_message(filters.command("decide"))
async def decide(_, message: Message):
    await message.reply_text(random.choice(DECISIONS))


@aera.on_message(filters.command(["8ball", "eightball"]))
async def eight_ball(_, message: Message):
    await message.reply_text("🎱 " + random.choice(EIGHT_BALL))


@aera.on_message(filters.command("table"))
async def flip_table(_, message: Message):
    await message.reply_text(random.choice(TABLES))


@aera.on_message(filters.command("shrug"))
async def shrug(_, message: Message):
    await message.reply_text("¯\\_(ツ)_/¯")


@aera.on_message(filters.command("rlg"))
async def random_face(_, message: Message):
    await message.reply_text(random.choice(FACES))


@aera.on_message(filters.command("runs"))
async def runs(_, message: Message):
    await message.reply_text(random.choice(RUN_LINES))


@aera.on_message(filters.command("weebify"))
async def weebify(_, message: Message):
    source = ""
    if len(message.command) > 1:
        source = message.text.split(None, 1)[1]
    elif message.reply_to_message:
        source = (message.reply_to_message.text or message.reply_to_message.caption or "")
    if not source:
        return await message.reply_text("Usage: /weebify <text> or reply to a text message.")
    if len(source) > 800:
        return await message.reply_text("Please keep the text under 800 characters.")
    await message.reply_text(source.lower().translate(WEEB_MAP))


@aera.on_message(filters.command("shout"))
async def shout(_, message: Message):
    source = message.text.split(None, 1)[1] if len(message.command) > 1 else ""
    if not source:
        return await message.reply_text("Usage: /shout <short text>")
    if len(source) > 50:
        return await message.reply_text("Please keep shout text under 50 characters.")
    lines = [" ".join(source)]
    for index, char in enumerate(source[1:]):
        lines.append(char + " " + "  " * index + char)
    result = "\n".join(lines)
    await message.reply_text(f"<pre>{html.escape(result)}</pre>", parse_mode=ParseMode.HTML)


__all__ = [
    "roll_dice", "toss_coin", "decide", "eight_ball", "flip_table",
    "shrug", "random_face", "runs", "weebify", "shout",
]
