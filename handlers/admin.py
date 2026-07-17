"""
handlers/admin.py
Admin-only management commands. Requires the caller to be either a global
bot admin (config.ADMIN_IDS) or a Telegram admin/owner of the group.
All commands are used by replying to the target user's message.
Group-only (see router-level filter).
"""

from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

import database as db
from utils.permissions import is_admin

router = Router(name="admin")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


async def _resolve_target(message: Message):
    """Returns the target user from a reply, or None with an error already sent."""
    if message.reply_to_message is None or message.reply_to_message.from_user is None:
        await message.answer("⚠️ باید روی پیام کاربر مورد نظر ریپلای کنی.")
        return None
    return message.reply_to_message.from_user


@router.message(Command("addcoin"))
async def cmd_addcoin(message: Message, command: CommandObject) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    amount_str = (command.args or "").strip()
    if not amount_str.isdigit():
        await message.answer("استفاده صحیح:\n<code>/addcoin [مبلغ]</code> (به همراه ریپلای)")
        return

    amount = int(amount_str)
    await db.get_or_create_user(target.id, message.chat.id, target.full_name)
    new_balance = await db.add_coins(target.id, message.chat.id, amount)
    await message.answer(f"✅ {amount:,} HopCoin به {target.full_name} اضافه شد. موجودی جدید: {new_balance:,}")


@router.message(Command("removecoin"))
async def cmd_removecoin(message: Message, command: CommandObject) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    amount_str = (command.args or "").strip()
    if not amount_str.isdigit():
        await message.answer("استفاده صحیح:\n<code>/removecoin [مبلغ]</code> (به همراه ریپلای)")
        return

    amount = int(amount_str)
    await db.get_or_create_user(target.id, message.chat.id, target.full_name)
    new_balance = await db.add_coins(target.id, message.chat.id, -amount)
    await message.answer(f"✅ {amount:,} HopCoin از {target.full_name} کم شد. موجودی جدید: {new_balance:,}")


@router.message(Command("setlevel"))
async def cmd_setlevel(message: Message, command: CommandObject) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    level_str = (command.args or "").strip()
    if not level_str.isdigit() or int(level_str) < 1:
        await message.answer("استفاده صحیح:\n<code>/setlevel [عدد]</code> (به همراه ریپلای)")
        return

    level = int(level_str)
    await db.get_or_create_user(target.id, message.chat.id, target.full_name)
    await db.set_level(target.id, message.chat.id, level)
    await message.answer(f"✅ Level {target.full_name} روی {level} تنظیم شد.")


@router.message(Command("ban"))
async def cmd_ban(message: Message) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    await db.get_or_create_user(target.id, message.chat.id, target.full_name)
    await db.set_banned(target.id, message.chat.id, True)
    await message.answer(f"🚫 {target.full_name} از سیستم بازی (کسب HopCoin/XP) محروم شد.")


@router.message(Command("unban"))
async def cmd_unban(message: Message) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    await db.set_banned(target.id, message.chat.id, False)
    await message.answer(f"✅ محرومیت {target.full_name} برداشته شد.")


@router.message(Command("reset"))
async def cmd_reset(message: Message) -> None:
    if not await is_admin(message.bot, message.chat.id, message.from_user.id):
        await message.answer("⛔ این دستور فقط برای ادمین‌هاست.")
        return

    target = await _resolve_target(message)
    if target is None:
        return

    await db.reset_user(target.id, message.chat.id)
    await message.answer(f"♻️ پروفایل بازی {target.full_name} کاملاً ریست شد.")
