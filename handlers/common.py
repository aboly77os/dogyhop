"""
handlers/common.py
Handles /start and /help (work everywhere), plus a fallback handler that
politely blocks any other command sent in a private chat with the bot.

This router MUST be included in the Dispatcher BEFORE the group-only
routers (economy, profile, shop, admin, games) so that /start and /help
are always resolved here first, but AFTER them if you want group routers
to take priority for their own commands. Since group routers filter on
chat.type, there is no actual conflict — see main.py.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import Message

router = Router(name="common")


HELP_TEXT = (
    "🐾 <b>DogyHop</b> — بازی اقتصادی و رقابتی گروهی\n\n"
    "این ربات فقط داخل <b>گروه‌ها</b> فعال است. برای شروع بازی من را به یک گروه اضافه کن "
    "و ادمینم کن تا فعالیت اعضا رو بسنجم.\n\n"
    "<b>دستورات اصلی (فقط داخل گروه):</b>\n"
    "💰 /balance — نمایش موجودی HopCoin\n"
    "👤 /profile — پروفایل کامل شما\n"
    "🏆 /top — لیدربورد گروه\n"
    "🛒 /shop — فروشگاه آیتم‌ها\n"
    "🎒 /inventory — وسایل خریداری‌شده\n\n"
    "<b>بانک:</b>\n"
    "🎁 /daily — پاداش روزانه\n"
    "💼 /work — کار کردن\n"
    "🕵️ /crime — ریسک کردن\n"
    "🥷 /rob — دزدی از یک کاربر (ریپلای کن)\n\n"
    "<b>شانس و رقابت:</b>\n"
    "🪙 /coinflip [مبلغ] [shir|khat] — شرط‌بندی شیر یا خط\n"
    "⚔️ /duel [مبلغ] — ریپلای روی پیام یک نفر برای دوئل\n\n"
    "<b>ماموریت و دستاورد:</b>\n"
    "📋 /mission — ماموریت روزانه\n"
    "🏅 /achievements — دستاوردهای شما\n\n"
    "برای ادمین‌های گروه دستورات مدیریتی جدا وجود دارد (/addcoin، /removecoin، /setlevel، /reset، /ban)."
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if message.chat.type == "private":
        await message.answer(
            "سلام! 👋 من <b>DogyHop</b> هستم، یک ربات بازی اقتصادی برای گروه‌های تلگرام.\n\n"
            "من را به یک گروه اضافه کن و ادمینم کن تا بازی شروع بشه.\n"
            "برای دیدن لیست دستورات از /help استفاده کن."
        )
    else:
        await message.answer(
            "🐾 <b>DogyHop</b> فعال شد! از همین الان با ارسال پیام، HopCoin و XP جمع کنید.\n"
            "برای دیدن دستورات از /help استفاده کنید."
        )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT)


# ---------------------------------------------------------------------------
# Fallback: any other command typed in a private chat gets a polite notice
# instead of being silently ignored or (worse) executed.
# ---------------------------------------------------------------------------
@router.message(F.chat.type == "private", F.text.startswith("/"))
async def private_command_blocked(message: Message, command: CommandObject | None = None) -> None:
    await message.answer(
        "⚠️ این دستور فقط داخل گروه‌ها قابل استفاده است.\n"
        "من را به یک گروه اضافه کن تا بتوانی بازی کنی. برای راهنما /help را بزن."
    )
