"""
config.py
Central configuration for the DogyHop bot.
All tunable game constants live here so gameplay balance can be changed
without touching handler logic.
"""

import os
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(dotenv_path=Path(".env"))
print(Path(".env").exists())
print(os.getenv("BOT_TOKEN"))

load_dotenv()

# ---------------------------------------------------------------------------
# Core bot settings
# ---------------------------------------------------------------------------
BOT_TOKEN: str = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN not found. Make sure it is set in your .env file."
    )

DB_PATH: str = os.getenv("DB_PATH", "dogyhop.db")

# List of Telegram user IDs allowed to use admin commands.
# Fill this with your own numeric Telegram ID(s), e.g. [123456789]
ADMIN_IDS: list[int] = [
    int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()
]

# ---------------------------------------------------------------------------
# Currency
# ---------------------------------------------------------------------------
CURRENCY_NAME = "HopCoin"
CURRENCY_EMOJI = "🪙"

# ---------------------------------------------------------------------------
# Message rewards / anti-spam
# ---------------------------------------------------------------------------
COINS_PER_MESSAGE = 25
XP_PER_MESSAGE_MIN = 10
XP_PER_MESSAGE_MAX = 20
MESSAGE_REWARD_COOLDOWN_SECONDS = 60  # only one reward per user per this many seconds

# ---------------------------------------------------------------------------
# Leveling
# ---------------------------------------------------------------------------
# XP required to go from `level` -> `level + 1`
# Formula: 100 * (level ** 2) + 100
def xp_required_for_level(level: int) -> int:
    return 100 * (level ** 2) + 100


# ---------------------------------------------------------------------------
# Bank / economy commands
# ---------------------------------------------------------------------------
DAILY_REWARD = 500
DAILY_COOLDOWN_SECONDS = 24 * 60 * 60

WORK_MIN_REWARD = 50
WORK_MAX_REWARD = 300
WORK_COOLDOWN_SECONDS = 60 * 60  # 1 hour

CRIME_MIN_REWARD = 100
CRIME_MAX_REWARD = 600
CRIME_FAIL_PENALTY = 250
CRIME_SUCCESS_CHANCE = 0.5
CRIME_COOLDOWN_SECONDS = 60 * 60  # 1 hour

ROB_SUCCESS_CHANCE = 0.4
ROB_MAX_STEAL_PERCENT = 0.25  # steal up to 25% of target's balance
ROB_MIN_TARGET_BALANCE = 100  # target must have at least this much to be robbed
ROB_FAIL_PENALTY = 150
ROB_COOLDOWN_SECONDS = 60 * 60  # 1 hour

# ---------------------------------------------------------------------------
# Games
# ---------------------------------------------------------------------------
COINFLIP_MIN_BET = 10
COINFLIP_MAX_BET = 100_000

DUEL_MIN_BET = 10
DUEL_MAX_BET = 100_000
DUEL_TIMEOUT_SECONDS = 60

# ---------------------------------------------------------------------------
# Missions (daily)
# ---------------------------------------------------------------------------
DAILY_MISSION_MESSAGE_GOAL = 20
DAILY_MISSION_COIN_REWARD = 500
DAILY_MISSION_XP_REWARD = 200

# ---------------------------------------------------------------------------
# Shop items: key -> (display name, price, description)
# ---------------------------------------------------------------------------
SHOP_ITEMS = {
    "name_color": {
        "name": "🎨 رنگ اسم اختصاصی",
        "price": 5000,
        "description": "نام شما در لیدربورد با رنگ ویژه نمایش داده می‌شود.",
    },
    "custom_tag": {
        "name": "👑 تگ اختصاصی",
        "price": 8000,
        "description": "یک تگ ویژه کنار نام شما در پروفایل نمایش داده می‌شود.",
    },
    "xp_boost": {
        "name": "⭐ Boost تجربه (۲۴ ساعت)",
        "price": 3000,
        "description": "به مدت ۲۴ ساعت XP دریافتی شما دو برابر می‌شود.",
    },
    "mystery_box": {
        "name": "🎁 جعبه شانس",
        "price": 2000,
        "description": "مقدار تصادفی HopCoin یا آیتم ویژه دریافت می‌کنید.",
    },
}
