"""Safe, non-violent text reactions adapted from GojoRobot."""
import random
from pyrogram import filters
from aera import aera

REACTIONS = [
    "( ͡° ͜ʖ ͡°)", "(｡◕‿◕｡)", "(＾▽＾)", "(⌒‿⌒)",
    "ヾ(⌐■_■)ノ♪", "ヽ(・∀・)ﾉ", "(づ｡◕‿‿◕｡)づ",
    "(￣▽￣)/♫", "└(＾＾)┐", "(ﾉ◕ヮ◕)ﾉ*:･ﾟ✧",
    "(¬‿¬)", "(•‿•)", "(✿◠‿◠)", "٩(ˊᗜˋ*)و",
]

@aera.on_message(filters.command("react"))
async def react_command(_, message):
    await message.reply_text(random.choice(REACTIONS))

__all__ = ["react_command"]