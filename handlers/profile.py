"""
handlers/profile.py
Profile, leaderboard, daily mission, and achievements display.
Group-only (see router-level filter).
"""

import time

from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

import config
import database as db
from utils import formatting

router = Router(name="profile")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))


ACHIEVEMENT_LABELS = {
    "first_level": "🥉 اولین Level",
    "messages_1000": "💬 ۱۰۰۰ پیام",
    "coins_100000": "💰 ۱۰۰ هزار HopCoin",
}


@router.message(Command("profile"))
async def cmd_profile(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    row = await db.get_or_create_user(user.id, chat_id, user.full_name)
    rank = await db.get_rank(user.id, chat_id, by="coins")

    xp_needed = config.xp_required_for_level(row.level)
    bar = formatting.progress_bar(row.xp, xp_needed)

    text = (
        f"👤 <b>پروفایل {user.full_name}</b>\n\n"
        f"🏆 رتبه گروه: <b>#{rank}</b>\n"
        f"📈 Level: <b>{row.level}</b>\n"
        f"✨ XP: <b>{row.xp} / {xp_needed}</b>\n"
        f"{bar}\n"
        f"{config.CURRENCY_EMOJI} {config.CURRENCY_NAME}: <b>{row.coins:,}</b>\n"
        f"💬 تعداد پیام‌ها: <b>{row.messages_count:,}</b>"
    )
    await message.answer(text)


@router.message(Command("top"))
async def cmd_top(message: Message, command: CommandObject) -> None:
    by = "coins"
    if command.args and command.args.strip().lower() in ("xp",):
        by = "xp"

    rows = await db.get_top(message.chat.id, by=by, limit=10)
    if not rows:
        await message.answer("هنوز کسی در این گروه امتیاز نگرفته.")
        return

    label = "HopCoin" if by == "coins" else "XP"
    lines = [f"🏆 <b>لیدربورد گروه بر اساس {label}</b>\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(rows, start=1):
        medal = medals[i - 1] if i <= 3 else f"{i}."
        value = r.coins if by == "coins" else r.xp
        lines.append(f"{medal} {r.username} — <b>{value:,}</b>")

    await message.answer("\n".join(lines))


@router.message(Command("mission"))
async def cmd_mission(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    row = await db.get_or_create_user(user.id, chat_id, user.full_name)

    today = time.strftime("%Y-%m-%d")
    progress = row.mission_messages if row.mission_date == today else 0
    goal = config.DAILY_MISSION_MESSAGE_GOAL

    if progress >= goal:
        if row.mission_claimed:
            await message.answer("✅ ماموریت امروز را کامل و جایزه‌اش را قبلاً دریافت کرده‌ای.")
            return

        await db.claim_mission(user.id, chat_id)
        await db.add_coins(user.id, chat_id, config.DAILY_MISSION_COIN_REWARD)
        await db.add_xp(user.id, chat_id, config.DAILY_MISSION_XP_REWARD)
        await message.answer(
            "🎉 ماموریت روزانه کامل شد!\n"
            f"جایزه: +{formatting.coin(config.DAILY_MISSION_COIN_REWARD)} و "
            f"+{config.DAILY_MISSION_XP_REWARD} XP"
        )
        return

    bar = formatting.progress_bar(progress, goal)
    await message.answer(
        "📋 <b>ماموریت روزانه</b>\n\n"
        f"ارسال {goal} پیام در گروه\n"
        f"{bar} {progress}/{goal}\n\n"
        f"جایزه: {formatting.coin(config.DAILY_MISSION_COIN_REWARD)} + {config.DAILY_MISSION_XP_REWARD} XP"
    )


@router.message(Command("achievements"))
async def cmd_achievements(message: Message) -> None:
    user = message.from_user
    chat_id = message.chat.id
    unlocked = await db.get_achievements(user.id, chat_id)

    if not unlocked:
        await message.answer("🏅 هنوز هیچ دستاوردی باز نکرده‌ای. فعالیت کن تا اولین دستاوردت رو بگیری!")
        return

    lines = ["🏅 <b>دستاوردهای تو:</b>\n"]
    for key in unlocked:
        lines.append(f"• {ACHIEVEMENT_LABELS.get(key, key)}")
    await message.answer("\n".join(lines))
