from pyrogram.enums import ChatMemberStatus as CMS
from pyrogram.errors import MediaCaptionTooLong
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup

from config import OWNER_USERNAME, SUPPORT_GRP

from aera import aera
from aera.database import dil
from aera.modules.helpers import (
    ABOUT_BTN,
    ABOUT_READ,
    ADMIN_READ,\n    ADMIN_HELP_BTN,\n    ADMIN_COMMAND_BACK,\n    ADMIN_COMMAND_PAGES,
    BACK,
    CHATBOT_BACK,
    CHATBOT_READ,
    DEV_OP,
    HELP_BTN,
    HELP_READ,
    HELP_PAGES,
    MUSIC_BACK_BTN,
    SOURCE_READ,
    START,
    TOOLS_DATA_READ,
)


async def _edit_menu_message(message, text, reply_markup=None, **kwargs):
    """Edit a menu message, replacing media when its caption cannot hold the text."""
    try:
        return await message.edit_text(
            text=text,
            reply_markup=reply_markup,
            **kwargs,
        )
    except MediaCaptionTooLong:
        # Telegram captions are limited to 1024 characters; send long menus
        # as a normal text message instead of trying to store them as captions.
        sent = await message.reply_text(
            text=text,
            reply_markup=reply_markup,
            **kwargs,
        )
        await message.delete()
        return sent


@aera.on_callback_query()
async def cb_handler(_, query: CallbackQuery):
    if query.data == "HELP":
        await _edit_menu_message(query.message, 
            text=HELP_READ,
            reply_markup=InlineKeyboardMarkup(HELP_BTN),
            disable_web_page_preview=True,
        )
    elif query.data == "CLOSE":
        await query.message.delete()
        await query.answer("ᴄʟᴏsᴇᴅ ᴍᴇɴᴜ!", show_alert=True)
    elif query.data == "BACK":
        await _edit_menu_message(query.message, 
            text=START,
            reply_markup=InlineKeyboardMarkup(DEV_OP),
        )
    elif query.data == "SOURCE":
        await _edit_menu_message(query.message, 
            text=SOURCE_READ,
            reply_markup=InlineKeyboardMarkup(BACK),
            disable_web_page_preview=True,
        )
    elif query.data == "ABOUT":
        await _edit_menu_message(query.message, 
            text=ABOUT_READ,
            reply_markup=InlineKeyboardMarkup(ABOUT_BTN),
            disable_web_page_preview=True,
        )
    elif query.data == "HELP_ADMIN":
        await _edit_menu_message(
            query.message,
            text=ADMIN_READ,
            reply_markup=InlineKeyboardMarkup(ADMIN_HELP_BTN),
            disable_web_page_preview=True,
        )
    elif query.data in ADMIN_COMMAND_PAGES:
        await _edit_menu_message(
            query.message,
            text=ADMIN_COMMAND_PAGES[query.data],
            reply_markup=InlineKeyboardMarkup(ADMIN_COMMAND_BACK),
            disable_web_page_preview=True,
        )
    elif query.data == "TOOLS_DATA":
        await _edit_menu_message(query.message, 
            text=TOOLS_DATA_READ,
            reply_markup=InlineKeyboardMarkup(CHATBOT_BACK),
        )
    elif query.data == "BACK_HELP":
        await _edit_menu_message(query.message, 
            text=HELP_READ,
            reply_markup=InlineKeyboardMarkup(HELP_BTN),
        )
    elif query.data == "CHATBOT_CMD":
        await _edit_menu_message(query.message, 
            text=CHATBOT_READ,
            reply_markup=InlineKeyboardMarkup(CHATBOT_BACK),
        )
    elif query.data == "CHATBOT_BACK":
        await _edit_menu_message(query.message, 
            text=HELP_READ,
            reply_markup=InlineKeyboardMarkup(HELP_BTN),
        )
    elif query.data in HELP_PAGES:
        await _edit_menu_message(query.message, 
            text=HELP_PAGES[query.data],
            reply_markup=InlineKeyboardMarkup(CHATBOT_BACK),
            disable_web_page_preview=True,
        )
    elif query.data == "addchat":
        user_id = query.from_user.id
        user_status = (await query.message.chat.get_member(user_id)).status
        if user_status not in [CMS.OWNER, CMS.ADMINISTRATOR]:
            return await query.answer(
                "ʏᴏᴜ'ʀᴇ ɴᴏᴛ ᴇᴠᴇɴ ᴀɴ ᴀᴅᴍɪɴ, ᴅᴏɴ'ᴛ ᴛʀʏ ᴛʜɪs ᴇxᴘʟᴏsɪᴠᴇ sʜɪᴛ!",
                show_alert=True,
            )
        else:
            is_dil = dil.find_one({"chat_id": query.message.chat.id})
            if not is_dil:
                await query.edit_message_text(f"**ᴄʜᴀᴛ-ʙᴏᴛ ᴀʟʀᴇᴀᴅʏ ᴇɴᴀʙʟᴇᴅ.**")
            if is_dil:
                dil.delete_one({"chat_id": query.message.chat.id})
                await query.edit_message_text(
                    f"**ᴄʜᴀᴛ-ʙᴏᴛ ᴇɴᴀʙʟᴇᴅ ʙʏ** {query.from_user.mention}."
                )
    elif query.data == "rmchat":
        user_id = query.from_user.id
        user_status = (await query.message.chat.get_member(user_id)).status
        if user_status not in [CMS.OWNER, CMS.ADMINISTRATOR]:
            await query.answer(
                "ʏᴏᴜ'ʀᴇ ɴᴏᴛ ᴇᴠᴇɴ ᴀɴ ᴀᴅᴍɪɴ, ᴅᴏɴ'ᴛ ᴛʀʏ ᴛʜɪs ᴇxᴘʟᴏsɪᴠᴇ sʜɪᴛ!",
                show_alert=True,
            )
            return
        else:
            is_dil = dil.find_one({"chat_id": query.message.chat.id})
            if not is_dil:
                dil.insert_one({"chat_id": query.message.chat.id})
                await query.edit_message_text(
                    f"**ᴄʜᴀᴛ-ʙᴏᴛ ᴅɪsᴀʙʟᴇᴅ ʙʏ** {query.from_user.mention}."
                )
            if is_dil:
                await query.edit_message_text("**ᴄʜᴀᴛ-ʙᴏᴛ ᴀʟʀᴇᴀᴅʏ ᴅɪsᴀʙʟᴇᴅ.**")
