"""
handlers/games.py
Chance-based and competitive mini-games: /coinflip, /duel, /giveaway.
Group-only (see router-level filter).

Duels and giveaways use small in-memory state dictionaries since they are
short-lived, time-boxed interactions — no need to persist them to SQLite.
"""

import asyncio
import random
import time

from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import config
import database as db
from utils import formatting

router = Router(name="games")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


# ---------------------------------------------------------------------------
# /coinflip <amount> <shir|khat>
# ---------------------------------------------------------------------------
@router.message(Command("coinflip"))
async def cmd_coinflip(message: Message, command: CommandObject) -> None:
    user = message.from_user
    chat_id = message.chat.id

    args = (command.args or "").split()
    if len(args) != 2 or args[1].lower() not in ("shir", "khat", "heads", "tails"):
        await message.answer(
            "استفاده صحیح:\n<code>/coinflip [مبلغ] [shir|khat]</code>\n"
            "مثال: <code>/coinflip 100 shir</code>"
        )
        return

    try:
        bet = int(args[0])
    except ValueError:
        await message.answer("مبلغ باید عدد باشد.")
        return

    if bet < config.COINFLIP_MIN_BET or bet > config.COINFLIP_MAX_BET:
        await message.answer(
            f"مبلغ شرط باید بین {config.COINFLIP_MIN_BET:,} و {config.COINFLIP_MAX_BET:,} باشد."
        )
        return

    choice = "shir" if args[1].lower() in ("shir", "heads") else "khat"

    row = await db.get_or_create_user(user.id, chat_id, user.full_name)
    if row.coins < bet:
        await message.answer("💸 موجودی کافی نداری!")
        return

    result = random.choice(["shir", "khat"])
    result_label = "شیر 🦁" if result == "shir" else "خط ➖"

    if result == choice:
        new_balance = await db.add_coins(user.id, chat_id, bet)
        await message.answer(
            f"🪙 سکه {result_label} افتاد! بردی!\n"
            f"{formatting.mention(user.id, user.full_name)} <b>+{formatting.coin(bet)}</b>\n"
            f"موجودی جدید: {formatting.coin(new_balance)}"
        )
    else:
        new_balance = await db.add_coins(user.id, chat_id, -bet)
        await message.answer(
            f"🪙 سکه {result_label} افتاد! باختی!\n"
            f"{formatting.mention(user.id, user.full_name)} <b>-{formatting.coin(bet)}</b>\n"
            f"موجودی جدید: {formatting.coin(new_balance)}"
        )


# ---------------------------------------------------------------------------
# /duel <amount>  (reply to the user you want to challenge)
# ---------------------------------------------------------------------------
# key: (chat_id, target_id) -> duel info
_pending_duels: dict[tuple[int, int], dict] = {}


@router.message(Command("duel"))
async def cmd_duel(message: Message, command: CommandObject) -> None:
    challenger = message.from_user
    chat_id = message.chat.id

    if message.reply_to_message is None or message.reply_to_message.from_user is None:
        await message.answer("⚔️ برای دوئل باید روی پیام حریف ریپلای کنی.")
        return

    target = message.reply_to_message.from_user
    if target.id == challenger.id:
        await message.answer("❌ نمی‌تونی با خودت دوئل کنی!")
        return
    if target.is_bot:
        await message.answer("❌ نمی‌تونی با یک ربات دوئل کنی!")
        return

    args = (command.args or "").strip()
    if not args.isdigit():
        await message.answer("استفاده صحیح:\n<code>/duel [مبلغ]</code> (به همراه ریپلای روی حریف)")
        return

    bet = int(args)
    if bet < config.DUEL_MIN_BET or bet > config.DUEL_MAX_BET:
        await message.answer(
            f"مبلغ شرط باید بین {config.DUEL_MIN_BET:,} و {config.DUEL_MAX_BET:,} باشد."
        )
        return

    challenger_row = await db.get_or_create_user(challenger.id, chat_id, challenger.full_name)
    if challenger_row.coins < bet:
        await message.answer("💸 موجودی کافی برای این شرط نداری!")
        return

    target_row = await db.get_or_create_user(target.id, chat_id, target.full_name)
    if target_row.coins < bet:
        await message.answer("❌ حریف موجودی کافی برای این شرط نداره.")
        return

    key = (chat_id, target.id)
    _pending_duels[key] = {
        "challenger_id": challenger.id,
        "challenger_name": challenger.full_name,
        "target_id": target.id,
        "target_name": target.full_name,
        "bet": bet,
        "expires_at": time.time() + config.DUEL_TIMEOUT_SECONDS,
    }

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ قبول دوئل", callback_data=f"duel_accept:{chat_id}:{target.id}"),
                InlineKeyboardButton(text="❌ رد دوئل", callback_data=f"duel_decline:{chat_id}:{target.id}"),
            ]
        ]
    )

    await message.answer(
        f"⚔️ {formatting.mention(challenger.id, challenger.full_name)} به "
        f"{formatting.mention(target.id, target.full_name)} پیشنهاد دوئل با شرط "
        f"<b>{formatting.coin(bet)}</b> داد!\n"
        f"({config.DUEL_TIMEOUT_SECONDS} ثانیه فرصت برای پاسخ)",
        reply_markup=keyboard,
    )


@router.callback_query(F.data.startswith("duel_accept:"))
async def on_duel_accept(callback: CallbackQuery) -> None:
    if callback.message is None or callback.from_user is None:
        await callback.answer()
        return

    _, chat_id_str, target_id_str = callback.data.split(":")
    chat_id, target_id = int(chat_id_str), int(target_id_str)
    key = (chat_id, target_id)
    duel = _pending_duels.get(key)

    if duel is None or time.time() > duel["expires_at"]:
        _pending_duels.pop(key, None)
        await callback.answer("این دوئل دیگر معتبر نیست.", show_alert=True)
        return

    if callback.from_user.id != target_id:
        await callback.answer("این دکمه برای تو نیست!", show_alert=True)
        return

    challenger_id = duel["challenger_id"]
    bet = duel["bet"]

    challenger_row = await db.get_or_create_user(challenger_id, chat_id, duel["challenger_name"])
    target_row = await db.get_or_create_user(target_id, chat_id, duel["target_name"])

    if challenger_row.coins < bet or target_row.coins < bet:
        _pending_duels.pop(key, None)
        await callback.answer()
        await callback.message.edit_text("❌ دوئل لغو شد: یکی از طرفین موجودی کافی ندارد.")
        return

    winner_id, loser_id = random.sample([challenger_id, target_id], 2)
    winner_name = duel["challenger_name"] if winner_id == challenger_id else duel["target_name"]
    loser_name = duel["target_name"] if winner_id == challenger_id else duel["challenger_name"]

    await db.add_coins(winner_id, chat_id, bet)
    await db.add_coins(loser_id, chat_id, -bet)

    _pending_duels.pop(key, None)
    await callback.answer()
    await callback.message.edit_text(
        f"⚔️ دوئل تمام شد!\n🏆 برنده: {formatting.mention(winner_id, winner_name)} "
        f"(+{formatting.coin(bet)})\n💀 بازنده: {formatting.mention(loser_id, loser_name)} "
        f"(-{formatting.coin(bet)})"
    )


@router.callback_query(F.data.startswith("duel_decline:"))
async def on_duel_decline(callback: CallbackQuery) -> None:
    if callback.message is None or callback.from_user is None:
        await callback.answer()
        return

    _, chat_id_str, target_id_str = callback.data.split(":")
    chat_id, target_id = int(chat_id_str), int(target_id_str)
    key = (chat_id, target_id)

    if callback.from_user.id != target_id:
        await callback.answer("این دکمه برای تو نیست!", show_alert=True)
        return

    _pending_duels.pop(key, None)
    await callback.answer()
    await callback.message.edit_text("❌ دوئل رد شد.")


# ---------------------------------------------------------------------------
# /giveaway <seconds> <prize description>
# ---------------------------------------------------------------------------
# key: (chat_id, message_id) -> set of participant ids
_giveaway_participants: dict[tuple[int, int], set[int]] = {}


@router.message(Command("giveaway"))
async def cmd_giveaway(message: Message, command: CommandObject) -> None:
    args = (command.args or "").split(maxsplit=1)
    if len(args) != 2 or not args[0].isdigit():
        await message.answer(
            "استفاده صحیح:\n<code>/giveaway [ثانیه] [توضیح جایزه]</code>\n"
            "مثال: <code>/giveaway 60 500 HopCoin</code>"
        )
        return

    duration = int(args[0])
    if duration < 10 or duration > 3600:
        await message.answer("مدت زمان قرعه‌کشی باید بین ۱۰ و ۳۶۰۰ ثانیه باشد.")
        return

    prize = args[1]
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🎉 شرکت در قرعه‌کشی", callback_data="giveaway_join")]]
    )

    sent = await message.answer(
        f"🎁 <b>قرعه‌کشی شروع شد!</b>\nجایزه: <b>{prize}</b>\n"
        f"⏳ {duration} ثانیه فرصت برای شرکت داری.\nروی دکمه زیر بزن تا شرکت کنی!",
        reply_markup=keyboard,
    )

    key = (message.chat.id, sent.message_id)
    _giveaway_participants[key] = set()

    asyncio.create_task(_end_giveaway(sent, key, prize, duration))


@router.callback_query(F.data == "giveaway_join")
async def on_giveaway_join(callback: CallbackQuery) -> None:
    if callback.message is None or callback.from_user is None:
        await callback.answer()
        return

    key = (callback.message.chat.id, callback.message.message_id)
    participants = _giveaway_participants.get(key)
    if participants is None:
        await callback.answer("این قرعه‌کشی دیگر فعال نیست.", show_alert=True)
        return

    if callback.from_user.id in participants:
        await callback.answer("قبلاً شرکت کرده‌ای! ✅", show_alert=True)
        return

    participants.add(callback.from_user.id)
    await callback.answer("🎉 با موفقیت در قرعه‌کشی شرکت کردی!", show_alert=True)


async def _end_giveaway(sent_message: Message, key: tuple[int, int], prize: str, duration: int) -> None:
    await asyncio.sleep(duration)
    participants = _giveaway_participants.pop(key, set())

    if not participants:
        await sent_message.edit_text(f"🎁 قرعه‌کشی جایزه «{prize}» به پایان رسید.\nهیچ‌کس شرکت نکرد. 😢")
        return

    winner_id = random.choice(list(participants))
    await sent_message.edit_text(
        f"🎁 قرعه‌کشی جایزه «{prize}» به پایان رسید!\n"
        f"🏆 برنده: {formatting.mention(winner_id, str(winner_id))}\n"
        f"تعداد شرکت‌کنندگان: {len(participants)}"
    )
