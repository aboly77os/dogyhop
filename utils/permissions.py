"""
utils/permissions.py
Admin permission checks: either a global bot admin (config.ADMIN_IDS) or a
Telegram group admin/owner of the current chat.
"""

from aiogram import Bot

import config


async def is_admin(bot: Bot, chat_id: int, user_id: int) -> bool:
    if user_id in config.ADMIN_IDS:
        return True

    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except Exception:
        return False

    return member.status in ("administrator", "creator")
