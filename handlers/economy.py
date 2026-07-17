"""
handlers/economy.py
Core economy loop: earning HopCoin/XP by chatting, and the bank commands
(/balance, /daily, /work, /crime, /rob).

This entire router only operates inside groups/supergroups — see the
router-level filter below. In private chats none of these handlers match,
so handlers/common.py's fallback takes over instead.
"""

import random
import time

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message

import config
import database as db
from utils import cooldown, formatting

router = Router(name="economy")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


# ---------------------------------------------------------------------------
# Passive reward for chatting (runs for every non-command text message)
# ---------------------------------------------------------------------------
@router.message(F.text, ~F.text.startswith("/"))
async def reward_for_message(message: Message) -> None:
    user = message.from_user
    if user is None or user.is_bot:
        return

    chat_id = message.chat.id
    user_row = await db.get_or_create_user(user.id, chat_id, user.full_name)
    if user_row.is_banned:
        return

    leveled_up = False
    new_level = user_row.level
    on_cooldown = cooldown.is_on_cooldown(user.id, chat_id, config.MESSAGE_REWARD_COOLDOWN_SECONDS)

    if not on_cooldown:
        cooldown.update_cooldown(user.id, chat_id)
        new_balance = await db.add_coins(user.id, chat_id, config.COINS_PER_MESSAGE)
        xp_gain = random.randint(config.XP_PER_MESSAGE_MIN, config.XP_PER_MESSAGE_MAX)
        _, new_level, leveled_up = await db.add_xp(user.id, chat_id, xp_gain)

        today = time.strftime("%Y-%m-%d")
        await db.bump_mission_progress(user.id, chat_id, today)

        if new_balance >= 100_000:
            newly = await db.unlock_achievement(user.id, chat_id, "coins_100000")
            if newly:
                await message.answer(
                    f"🏅 {formatting.mention(user.id, user.full_name)} دستاورد «۱۰۰ هزار HopCoin» را باز کرد!"
                )

    # message count (and the achievement tied to it) always advance,
    # cooldown only withholds the coin/XP reward, not the count itself
    await db.increment_messages(user.id, chat_id)

    if leveled_up:
        await message.answer(
            f"🎉 {formatting.mention(user.id, user.full_name)} به <b>Level {new_level}</b> رسید! تبریک!"
        )
        if new_level >= 2:
            newly = await db.unlock_achievement(user.id, chat_id, "first_level")
            if newly:
                await message.answer(
                    f"🏅 {formatting.mention(user.id, user.full_name)} دستاورد «اولین Level» را باز کرد!"
                )

    if user_row.messages_count + 1 == 1000:
        newly = await db.unlock_achievement(user.id, chat_id, "messages_1000")
        if newly:
            await message.answer(
                f"🏅 {formatting.mention(user.id, user.full_name)} دستاورد «۱۰۰۰ پیام» را باز کرد!"
            )


# ---------------------------------------------------------------------------
# /balance
# ---------------------------------------------------------------------------
@router.message(Command("balance"))
async def cmd_balance(message: Message) -> None:
    user = message.from_user
    row = await db.get_or_create_user(user.id, message.chat.id, user.full_name)
    await message.answer(
        f"💰 موجودی {formatting.mention(user.id, user.full_name)}: <b>{formatting.coin(row.coins)}</b>"
    )


# ---------------------------------------------------------------------------
# /daily
# ---------------------------------------------------------------------------
@router.message(Command("daily"))
async def cmd_daily(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    row = await db.get_or_create_user(user.id, chat_id, user.full_name)

    now = int(time.time())
    elapsed = now - row.last_daily_ts
    if elapsed < config.DAILY_COOLDOWN_SECONDS:
        remaining = config.DAILY_COOLDOWN_SECONDS - elapsed
        hours, remainder = divmod(remaining, 3600)
        minutes = remainder // 60
        await message.answer(
            f"⏳ پاداش روزانه را قبلاً گرفتی. {hours} ساعت و {minutes} دقیقه دیگر دوباره امتحان کن."
        )
        return

    await db.set_cooldown(user.id, chat_id, "last_daily_ts", now)
    new_balance = await db.add_coins(user.id, chat_id, config.DAILY_REWARD)
    await message.answer(
        f"🎁 {formatting.mention(user.id, user.full_name)} پاداش روزانه گرفت: "
        f"<b>+{formatting.coin(config.DAILY_REWARD)}</b>\nموجودی جدید: {formatting.coin(new_balance)}"
    )


# ---------------------------------------------------------------------------
# /work
# ---------------------------------------------------------------------------
@router.message(Command("work"))
async def cmd_work(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    row = await db.get_or_create_user(user.id, chat_id, user.full_name)

    now = int(time.time())
    elapsed = now - row.last_work_ts
    if elapsed < config.WORK_COOLDOWN_SECONDS:
        remaining = config.WORK_COOLDOWN_SECONDS - elapsed
        minutes = remaining // 60
        await message.answer(f"⏳ برای کار کردن دوباره باید {minutes} دقیقه صبر کنی.")
        return

    await db.set_cooldown(user.id, chat_id, "last_work_ts", now)
    earned = random.randint(config.WORK_MIN_REWARD, config.WORK_MAX_REWARD)
    new_balance = await db.add_coins(user.id, chat_id, earned)

    jobs = ["نگهبانی گروه", "تعمیر ربات‌ها", "پیک‌رسانی HopCoin", "طراحی استیکر", "مدیریت انبار"]
    await message.answer(
        f"💼 {formatting.mention(user.id, user.full_name)} با شغل «{random.choice(jobs)}» "
        f"<b>+{formatting.coin(earned)}</b> کسب کرد!\nموجودی جدید: {formatting.coin(new_balance)}"
    )


# ---------------------------------------------------------------------------
# /crime
# ---------------------------------------------------------------------------
@router.message(Command("crime"))
async def cmd_crime(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    row = await db.get_or_create_user(user.id, chat_id, user.full_name)

    now = int(time.time())
    elapsed = now - row.last_crime_ts
    if elapsed < config.CRIME_COOLDOWN_SECONDS:
        remaining = config.CRIME_COOLDOWN_SECONDS - elapsed
        minutes = remaining // 60
        await message.answer(f"⏳ برای ریسک دوباره باید {minutes} دقیقه صبر کنی.")
        return

    await db.set_cooldown(user.id, chat_id, "last_crime_ts", now)

    if random.random() < config.CRIME_SUCCESS_CHANCE:
        earned = random.randint(config.CRIME_MIN_REWARD, config.CRIME_MAX_REWARD)
        new_balance = await db.add_coins(user.id, chat_id, earned)
        await message.answer(
            f"🕵️ نقشه گرفت! {formatting.mention(user.id, user.full_name)} "
            f"<b>+{formatting.coin(earned)}</b> به دست آورد.\nموجودی جدید: {formatting.coin(new_balance)}"
        )
    else:
        new_balance = await db.add_coins(user.id, chat_id, -config.CRIME_FAIL_PENALTY)
        await message.answer(
            f"🚨 لو رفتی! {formatting.mention(user.id, user.full_name)} "
            f"<b>-{formatting.coin(config.CRIME_FAIL_PENALTY)}</b> جریمه شد.\nموجودی جدید: {formatting.coin(new_balance)}"
        )


# ---------------------------------------------------------------------------
# /rob (reply to the user you want to rob)
# ---------------------------------------------------------------------------
@router.message(Command("rob"))
async def cmd_rob(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id

    if message.reply_to_message is None or message.reply_to_message.from_user is None:
        await message.answer("🥷 برای دزدی باید روی پیام کسی که می‌خوای ازش بدزدی ریپلای کنی.")
        return

    target = message.reply_to_message.from_user
    if target.id == user.id:
        await message.answer("❌ نمی‌تونی از خودت بدزدی!")
        return
    if target.is_bot:
        await message.answer("❌ نمی‌تونی از یک ربات بدزدی!")
        return

    robber_row = await db.get_or_create_user(user.id, chat_id, user.full_name)
    now = int(time.time())
    elapsed = now - robber_row.last_rob_ts
    if elapsed < config.ROB_COOLDOWN_SECONDS:
        remaining = config.ROB_COOLDOWN_SECONDS - elapsed
        minutes = remaining // 60
        await message.answer(f"⏳ برای دزدی دوباره باید {minutes} دقیقه صبر کنی.")
        return

    target_row = await db.get_or_create_user(target.id, chat_id, target.full_name)
    if target_row.coins < config.ROB_MIN_TARGET_BALANCE:
        await message.answer("❌ این فرد موجودی کافی برای دزدی نداره.")
        return

    await db.set_cooldown(user.id, chat_id, "last_rob_ts", now)

    if random.random() < config.ROB_SUCCESS_CHANCE:
        stolen = int(target_row.coins * random.uniform(0.05, config.ROB_MAX_STEAL_PERCENT))
        stolen = max(stolen, 1)
        await db.add_coins(target.id, chat_id, -stolen)
        new_balance = await db.add_coins(user.id, chat_id, stolen)
        await message.answer(
            f"🥷 {formatting.mention(user.id, user.full_name)} از "
            f"{formatting.mention(target.id, target.full_name)} <b>{formatting.coin(stolen)}</b> دزدید!\n"
            f"موجودی جدید: {formatting.coin(new_balance)}"
        )
    else:
        new_balance = await db.add_coins(user.id, chat_id, -config.ROB_FAIL_PENALTY)
        await message.answer(
            f"🚨 {formatting.mention(user.id, user.full_name)} حین دزدی گیر افتاد و "
            f"<b>-{formatting.coin(config.ROB_FAIL_PENALTY)}</b> جریمه شد.\nموجودی جدید: {formatting.coin(new_balance)}"
        )
