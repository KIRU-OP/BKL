"""Pokemon lookup adapted from GojoRobot using the public PokeAPI.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
"""
import asyncio
import html
import re

import httpx
from pyrogram import filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

from aera import aera


POKEAPI = "https://pokeapi.co/api/v2"


def _slug(value: str) -> str:
    return re.sub(r"\s+", "-", value.strip().lower())


@aera.on_message(filters.command("pokedex"))
async def pokedex_lookup(_, message: Message):
    name = message.text.split(None, 1)[1].strip() if len(message.command) > 1 else ""
    if not name:
        return await message.reply_text("Usage: /pokedex <Pokemon name>")
    if len(name) > 60:
        return await message.reply_text("Please keep the Pokemon name under 60 characters.")

    status = await message.reply_text("Searching the Pokedex…")
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            pokemon_response = await client.get(f"{POKEAPI}/pokemon/{_slug(name)}")
            if pokemon_response.status_code == 404:
                return await status.edit_text("Pokemon not found. Check the spelling.")
            pokemon_response.raise_for_status()
            pokemon = pokemon_response.json()

            species_response = await client.get(pokemon["species"]["url"])
            species_response.raise_for_status()
            species = species_response.json()

        description = next(
            (
                entry["flavor_text"].replace("\\n", " ").replace("\\f", " ")
                for entry in species.get("flavor_text_entries", [])
                if entry.get("language", {}).get("name") == "en"
            ),
            "No description available.",
        )
        types = ", ".join(item["type"]["name"].title() for item in pokemon.get("types", []))
        abilities = ", ".join(item["ability"]["name"].replace("-", " ").title()
                              for item in pokemon.get("abilities", []))
        stats = ", ".join(
            f"{item['stat']['name'].replace('-', ' ').title()}: {item['base_stat']}"
            for item in pokemon.get("stats", [])
        )
        height = pokemon.get("height", 0) / 10
        weight = pokemon.get("weight", 0) / 10
        image_url = (
            pokemon.get("sprites", {})
            .get("other", {})
            .get("official-artwork", {})
            .get("front_default")
        )
        caption = (
            f"<b>{html.escape(pokemon['name'].title())}</b>  ·  #{pokemon['id']}\n"
            f"Type: {html.escape(types or 'N/A')}\n"
            f"Abilities: {html.escape(abilities or 'N/A')}\n"
            f"Height: {height:g} m  ·  Weight: {weight:g} kg\n"
            f"Stats: {html.escape(stats or 'N/A')}\n\n"
            f"{html.escape(description[:900])}"
        )
        if image_url:
            await message.reply_photo(image_url, caption=caption, parse_mode=ParseMode.HTML)
            await status.delete()
        else:
            await status.edit_text(caption, parse_mode=ParseMode.HTML)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError) as exc:
        await status.edit_text(f"Pokedex lookup failed: {html.escape(str(exc)[:200])}")


__all__ = ["pokedex_lookup"]
