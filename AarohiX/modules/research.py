"""Telegram commands for AarohiX web and GitHub research."""
from pyrogram import filters
from pyrogram.enums import ParseMode

from AarohiX import LOGGER, AarohiX
from AarohiX.research import github_file, github_repository, open_public_page, search_web


@AarohiX.on_message(filters.command("search"))
async def search_command(_, message):
    query = " ".join(message.command[1:]).strip()
    if not query:
        return await message.reply_text("Use: /search <what you want to find>")
    status = await message.reply_text("Web par search kar rahi hoon...")
    try:
        results = await search_web(query, limit=5)
        if not results:
            return await status.edit_text("Is query ke liye readable search results nahi mile.")
        lines = [f"Search results for: {query}", ""]
        for number, item in enumerate(results, 1):
            lines.append(f"{number}. {item['title']}\n{item['url']}\n{item['snippet']}")
        await status.edit_text("\n\n".join(lines)[:3900], disable_web_page_preview=True, parse_mode=ParseMode.DISABLED)
    except Exception as error:
        LOGGER.warning("Web search failed: %s", error)
        await status.edit_text("Abhi web search available nahi hai. Thodi der baad try karo.")


@AarohiX.on_message(filters.command("youtube"))
async def youtube_command(_, message):
    query = " ".join(message.command[1:]).strip()
    if not query:
        return await message.reply_text("Use: /youtube <video topic or title>")
    status = await message.reply_text("YouTube videos search kar rahi hoon...")
    try:
        results = await search_web("site:youtube.com/watch " + query, limit=7)
        if not results:
            return await status.edit_text(
                "YouTube ke liye abhi live search results nahi mile. Thodi der baad dobara try karo.",
                parse_mode=ParseMode.DISABLED,
            )
        lines = [f"YouTube search results: {query}", ""]
        for number, item in enumerate(results, 1):
            lines.append(f"{number}. {item['title']}\\n{item['url']}\\n{item['snippet']}")
        await status.edit_text(
            "\\n\\n".join(lines)[:3900],
            disable_web_page_preview=True,
            parse_mode=ParseMode.DISABLED,
        )
    except Exception as error:
        LOGGER.warning("YouTube search failed: %s", error)
        await status.edit_text(
            "YouTube live search abhi fail hui: " + str(error)[:800],
            parse_mode=ParseMode.DISABLED,
        )


@AarohiX.on_message(filters.command("github"))
async def github_command(_, message):
    parts = message.command[1:]
    if not parts:
        return await message.reply_text("Use: /github owner/repository [path/to/file]")
    target = parts[0]
    path = " ".join(parts[1:]).strip()
    status = await message.reply_text("GitHub repository check kar rahi hoon...")
    try:
        if path:
            item = await github_file(target, path)
            text = f"GitHub file: {item['path']}\n{item['url']}\n\n{item['content']}"
        else:
            repo = await github_repository(target)
            text = (
                f"GitHub: {repo['name']}\n"
                f"Description: {repo['description']}\n"
                f"Language: {repo['language']}\n"
                f"Default branch: {repo['default_branch']}\n"
                f"Stars: {repo['stars']} | Forks: {repo['forks']}\n"
                f"Last updated: {repo['updated']}\n"
                f"Repository: {repo['url']}"
            )
            if repo["readme"]:
                text += "\n\nREADME preview:\n" + repo["readme"][:1200]
        await status.edit_text(text[:3900], disable_web_page_preview=True, parse_mode=ParseMode.DISABLED)
    except Exception as error:
        LOGGER.warning("GitHub lookup failed: %s", error)
        await status.edit_text(str(error)[:3500])


@AarohiX.on_message(filters.command("open"))
async def open_command(_, message):
    target = " ".join(message.command[1:]).strip()
    if not target:
        return await message.reply_text("Use: /open https://example.com")
    status = await message.reply_text("Public page read kar rahi hoon...")
    try:
        page = await open_public_page(target)
        body = page["text"].strip() or "Page par readable text nahi mila."
        await status.edit_text(
            f"Page: {page['url']}\n\n{body}"[:3900],
            disable_web_page_preview=True,
            parse_mode=ParseMode.DISABLED,
        )
    except Exception as error:
        LOGGER.warning("Public page fetch failed: %s", error)
        await status.edit_text(str(error)[:3500])
