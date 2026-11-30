"""Safe ZIP utilities adapted from GojoRobot for Aera.

Original project: https://github.com/shreyashrangrej/GojoRobot
License: GPL-3.0; this adapted module retains attribution.
Archives are size-limited and extraction rejects unsafe paths and symlinks.
"""
import os
import stat
import tempfile
import zipfile
from pathlib import PurePosixPath

from pyrogram import filters
from pyrogram.types import Message

from aera import aera


MAX_INPUT_BYTES = 20 * 1024 * 1024
MAX_EXTRACT_BYTES = 40 * 1024 * 1024
MAX_FILES = 30


def _safe_members(archive: zipfile.ZipFile):
    members = []
    total_size = 0
    for info in archive.infolist():
        if info.is_dir():
            continue
        path = PurePosixPath(info.filename)
        mode = info.external_attr >> 16
        if (
            path.is_absolute()
            or ".." in path.parts
            or "\\" in info.filename
            or not path.parts
            or stat.S_ISLNK(mode)
        ):
            raise ValueError("The ZIP contains an unsafe file path.")
        if len(members) >= MAX_FILES:
            raise ValueError(f"ZIP may contain at most {MAX_FILES} files.")
        if info.file_size > MAX_EXTRACT_BYTES:
            raise ValueError("A file inside the ZIP is too large.")
        total_size += info.file_size
        if total_size > MAX_EXTRACT_BYTES:
            raise ValueError("The uncompressed ZIP size exceeds the 40 MB limit.")
        members.append((info, path))
    return members


@aera.on_message(filters.command("zip"))
async def zip_replied_file(_, message: Message):
    replied = message.reply_to_message
    if not replied or not replied.media:
        return await message.reply_text("Reply to a file or document with /zip.")
    size = getattr(replied.document, "file_size", None) if replied.document else None
    if size and size > MAX_INPUT_BYTES:
        return await message.reply_text("The input file must be 20 MB or smaller.")

    status = await message.reply_text("Compressing the replied file…")
    try:
        with tempfile.TemporaryDirectory(prefix="aera_zip_") as folder:
            downloaded = await aera.download_media(replied, file_name=folder + "/")
            if not downloaded or not os.path.isfile(downloaded):
                return await status.edit_text("Could not download the replied file.")
            if os.path.getsize(downloaded) > MAX_INPUT_BYTES:
                return await status.edit_text("The input file must be 20 MB or smaller.")

            archive_path = os.path.join(folder, "archive.zip")
            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.write(downloaded, arcname=os.path.basename(downloaded))
            await message.reply_document(archive_path, caption="Compressed file")
            await status.delete()
    except Exception as exc:
        await status.edit_text(f"ZIP operation failed: {str(exc)[:200]}")


@aera.on_message(filters.command("unzip"))
async def unzip_replied_file(_, message: Message):
    replied = message.reply_to_message
    if not replied or not replied.document:
        return await message.reply_text("Reply to a ZIP document with /unzip.")
    if replied.document.file_size and replied.document.file_size > MAX_INPUT_BYTES:
        return await message.reply_text("The ZIP file must be 20 MB or smaller.")

    status = await message.reply_text("Checking the ZIP archive…")
    try:
        with tempfile.TemporaryDirectory(prefix="aera_unzip_") as folder:
            downloaded = await aera.download_media(replied, file_name=folder + "/")
            if not downloaded or not zipfile.is_zipfile(downloaded):
                return await status.edit_text("The replied document is not a valid ZIP archive.")

            output_folder = os.path.join(folder, "files")
            os.makedirs(output_folder, exist_ok=True)
            with zipfile.ZipFile(downloaded, "r") as archive:
                members = _safe_members(archive)
                if not members:
                    return await status.edit_text("The ZIP archive contains no files.")
                extracted = []
                for info, relative_path in members:
                    target = os.path.join(output_folder, *relative_path.parts)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with archive.open(info, "r") as source, open(target, "wb") as dest:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            dest.write(chunk)
                    extracted.append(target)

            await status.edit_text(f"Extracted {len(extracted)} file(s). Sending them…")
            for path in extracted:
                await message.reply_document(path, caption=os.path.basename(path))
            await status.delete()
    except (zipfile.BadZipFile, OSError, ValueError, RuntimeError) as exc:
        await status.edit_text(f"Could not extract ZIP: {str(exc)[:200]}")


__all__ = ["zip_replied_file", "unzip_replied_file"]
