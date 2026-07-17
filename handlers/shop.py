"""
handlers/shop.py
Shop browsing + purchase flow (inline buttons) and inventory display.
Group-only (see router-level filter).
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
import database as db
from utils import formatting

router = Router(name="shop")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


def _shop_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for key, item in config.SHOP_ITEMS.items():
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"{item['name']} — {item['price']:,} {config.CURRENCY_EMOJI}",
                    callback_data=f"buy:{key}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("shop"))
async def cmd_shop(message: Message) -> None:
    lines = ["🛒 <b>فروشگاه DogyHop</b>\n"]
    for item in config.SHOP_ITEMS.values():
        lines.append(f"{item['name']} — <b>{item['price']:,} {config.CURRENCY_EMOJI}</b>\n{item['description']}\n")

    await message.answer("\n".join(lines), reply_markup=_shop_keyboard())


@router.callback_query(F.data.startswith("buy:"))
async def on_buy_click(callback: CallbackQuery) -> None:
    if callback.message is None or callback.from_user is None:
        await callback.answer()
        return

    item_key = callback.data.split(":", 1)[1]
    item = config.SHOP_ITEMS.get(item_key)
    if item is None:
        await callback.answer("این آیتم دیگر موجود نیست.", show_alert=True)
        return

    user_id = callback.from_user.id
    chat_id = callback.message.chat.id
    row = await db.get_or_create_user(user_id, chat_id, callback.from_user.full_name)

    if row.coins < item["price"]:
        await callback.answer("💸 موجودی کافی نداری!", show_alert=True)
        return

    await db.add_coins(user_id, chat_id, -item["price"])
    await db.add_item(user_id, chat_id, item_key, 1)

    await callback.answer(f"✅ {item['name']} خریداری شد!", show_alert=True)


@router.message(Command("inventory"))
async def cmd_inventory(message: Message) -> None:
    user = message.from_user
    items = await db.get_inventory(user.id, message.chat.id)

    if not items:
        await message.answer("🎒 کیف وسایل تو خالیه. سری به /shop بزن!")
        return

    lines = ["🎒 <b>وسایل تو:</b>\n"]
    for key, quantity in items:
        item = config.SHOP_ITEMS.get(key)
        name = item["name"] if item else key
        lines.append(f"{name} × {quantity}")

    await message.answer("\n".join(lines))
