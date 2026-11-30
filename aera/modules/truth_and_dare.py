"""Safe, text-only Truth or Dare prompts adapted from GojoRobot.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
Prompts avoid sexual content, dangerous stunts, privacy exposure, and harassment.
"""
import random

from pyrogram import filters
from pyrogram.types import Message

from aera import aera


TRUTHS = (
    "What is one skill you would like to learn?",
    "What is the funniest harmless mistake you have made?",
    "Which book, game, or movie would you recommend to everyone?",
    "What is one small thing that always improves your day?",
    "What subject would you happily teach someone?",
    "What is a hobby you want to try?",
    "Which fictional place would you like to visit?",
    "What is the kindest thing someone has done for you?",
    "What is a goal you are working toward?",
    "What is one thing you used to find difficult but can do now?",
)

DARES = (
    "Describe your day using exactly five words.",
    "Say the alphabet backwards as far as you can.",
    "Draw a cat in 20 seconds and describe it.",
    "Make up a two-line jingle about your favourite snack.",
    "Name five animals in ten seconds.",
    "Explain your favourite hobby without saying its name.",
    "Invent a new holiday and explain how people celebrate it.",
    "Write a tiny story that includes a cloud, a bicycle, and a mango.",
    "Try speaking like a news presenter for your next sentence.",
    "Give the group a fun, family-friendly riddle.",
)


@aera.on_message(filters.command("truth"))
async def truth_prompt(_, message: Message):
    await message.reply_text("Truth: " + random.choice(TRUTHS))


@aera.on_message(filters.command("dare"))
async def dare_prompt(_, message: Message):
    await message.reply_text("Dare: " + random.choice(DARES))


__all__ = ["truth_prompt", "dare_prompt"]
