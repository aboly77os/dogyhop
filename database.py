"""
database.py
All persistence lives here. SQLite via aiosqlite for now; if the project
outgrows SQLite, only this file needs to change (swap to PostgreSQL with
the same function signatures).
"""

import time
from dataclasses import dataclass
from typing import Optional 

import aiosqlite

import config

_CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER NOT NULL,
    chat_id INTEGER NOT NULL,
    username TEXT,
    coins INTEGER NOT NULL DEFAULT 0,
    xp INTEGER NOT NULL DEFAULT 0,
    level INTEGER NOT NULL DEFAULT 1,
    messages_count INTEGER NOT NULL DEFAULT 0,
    last_message_ts INTEGER NOT NULL DEFAULT 0,
    last_daily_ts INTEGER NOT NULL DEFAULT 0,
    last_work_ts INTEGER NOT NULL DEFAULT 0,
    last_crime_ts INTEGER NOT NULL DEFAULT 0,
    last_rob_ts INTEGER NOT NULL DEFAULT 0,
    is_banned INTEGER NOT NULL DEFAULT 0,
    mission_messages INTEGER NOT NULL DEFAULT 0,
    mission_date TEXT NOT NULL DEFAULT '',
    mission_claimed INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, chat_id)
);
"""

_CREATE_INVENTORY_TABLE = """
CREATE TABLE IF NOT EXISTS inventory (
    user_id INTEGER NOT NULL,
    chat_id INTEGER NOT NULL,
    item_key TEXT NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, chat_id, item_key)
);
"""

_CREATE_ACHIEVEMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS achievements (
    user_id INTEGER NOT NULL,
    chat_id INTEGER NOT NULL,
    achievement_key TEXT NOT NULL,
    unlocked_at INTEGER NOT NULL,
    PRIMARY KEY (user_id, chat_id, achievement_key)
);
"""


@dataclass
class UserRow:
    user_id: int
    chat_id: int
    username: str
    coins: int
    xp: int
    level: int
    messages_count: int
    last_message_ts: int
    last_daily_ts: int
    last_work_ts: int
    last_crime_ts: int
    last_rob_ts: int
    is_banned: int
    mission_messages: int
    mission_date: str
    mission_claimed: int


async def init_db() -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute(_CREATE_USERS_TABLE)
        await db.execute(_CREATE_INVENTORY_TABLE)
        await db.execute(_CREATE_ACHIEVEMENTS_TABLE)
        await db.commit()


def _row_to_user(row) -> UserRow:
    return UserRow(*row)


async def get_or_create_user(user_id: int, chat_id: int, username: str) -> UserRow:
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = None
        cursor = await db.execute(
            "SELECT user_id, chat_id, username, coins, xp, level, messages_count, "
            "last_message_ts, last_daily_ts, last_work_ts, last_crime_ts, last_rob_ts, "
            "is_banned, mission_messages, mission_date, mission_claimed "
            "FROM users WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        row = await cursor.fetchone()
        if row is None:
            await db.execute(
                "INSERT INTO users (user_id, chat_id, username) VALUES (?, ?, ?)",
                (user_id, chat_id, username),
            )
            await db.commit()
            cursor = await db.execute(
                "SELECT user_id, chat_id, username, coins, xp, level, messages_count, "
                "last_message_ts, last_daily_ts, last_work_ts, last_crime_ts, last_rob_ts, "
                "is_banned, mission_messages, mission_date, mission_claimed "
                "FROM users WHERE user_id = ? AND chat_id = ?",
                (user_id, chat_id),
            )
            row = await cursor.fetchone()
        else:
            # keep username fresh
            if row[2] != username:
                await db.execute(
                    "UPDATE users SET username = ? WHERE user_id = ? AND chat_id = ?",
                    (username, user_id, chat_id),
                )
                await db.commit()
        return _row_to_user(row)


async def update_username(user_id: int, chat_id: int, username: str) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET username = ? WHERE user_id = ? AND chat_id = ?",
            (username, user_id, chat_id),
        )
        await db.commit()


async def add_coins(user_id: int, chat_id: int, amount: int) -> int:
    """Adds (or subtracts, if amount is negative) coins. Returns new balance."""
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET coins = MAX(coins + ?, 0) WHERE user_id = ? AND chat_id = ?",
            (amount, user_id, chat_id),
        )
        await db.commit()
        cursor = await db.execute(
            "SELECT coins FROM users WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        row = await cursor.fetchone()
        return row[0] if row else 0


async def set_coins(user_id: int, chat_id: int, amount: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET coins = ? WHERE user_id = ? AND chat_id = ?",
            (max(amount, 0), user_id, chat_id),
        )
        await db.commit()


async def add_xp(user_id: int, chat_id: int, amount: int) -> tuple[int, int, bool]:
    """
    Adds XP and handles level-ups.
    Returns (new_xp, new_level, leveled_up)
    """
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT xp, level FROM users WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        row = await cursor.fetchone()
        if row is None:
            return 0, 1, False

        xp, level = row
        xp += amount
        leveled_up = False

        while xp >= config.xp_required_for_level(level):
            xp -= config.xp_required_for_level(level)
            level += 1
            leveled_up = True

        await db.execute(
            "UPDATE users SET xp = ?, level = ? WHERE user_id = ? AND chat_id = ?",
            (xp, level, user_id, chat_id),
        )
        await db.commit()
        return xp, level, leveled_up


async def set_level(user_id: int, chat_id: int, level: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET level = ?, xp = 0 WHERE user_id = ? AND chat_id = ?",
            (level, user_id, chat_id),
        )
        await db.commit()


async def increment_messages(user_id: int, chat_id: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET messages_count = messages_count + 1 WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        await db.commit()


async def set_last_message_ts(user_id: int, chat_id: int, ts: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET last_message_ts = ? WHERE user_id = ? AND chat_id = ?",
            (ts, user_id, chat_id),
        )
        await db.commit()


async def get_profile(user_id: int, chat_id: int) -> Optional[UserRow]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, chat_id, username, coins, xp, level, messages_count, "
            "last_message_ts, last_daily_ts, last_work_ts, last_crime_ts, last_rob_ts, "
            "is_banned, mission_messages, mission_date, mission_claimed "
            "FROM users WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        row = await cursor.fetchone()
        return _row_to_user(row) if row else None


async def get_rank(user_id: int, chat_id: int, by: str = "coins") -> int:
    column = "coins" if by == "coins" else "xp"
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            f"SELECT COUNT(*) FROM users WHERE chat_id = ? AND {column} > "
            f"(SELECT {column} FROM users WHERE user_id = ? AND chat_id = ?)",
            (chat_id, user_id, chat_id),
        )
        row = await cursor.fetchone()
        return (row[0] if row else 0) + 1


async def get_top(chat_id: int, by: str = "coins", limit: int = 10) -> list[UserRow]:
    column = "coins" if by == "coins" else "xp"
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT user_id, chat_id, username, coins, xp, level, messages_count, "
            "last_message_ts, last_daily_ts, last_work_ts, last_crime_ts, last_rob_ts, "
            "is_banned, mission_messages, mission_date, mission_claimed "
            f"FROM users WHERE chat_id = ? ORDER BY {column} DESC LIMIT ?",
            (chat_id, limit),
        )
        rows = await cursor.fetchall()
        return [_row_to_user(r) for r in rows]


async def set_cooldown(user_id: int, chat_id: int, field: str, ts: int) -> None:
    """field must be one of: last_daily_ts, last_work_ts, last_crime_ts, last_rob_ts"""
    allowed = {"last_daily_ts", "last_work_ts", "last_crime_ts", "last_rob_ts"}
    if field not in allowed:
        raise ValueError(f"Invalid cooldown field: {field}")
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            f"UPDATE users SET {field} = ? WHERE user_id = ? AND chat_id = ?",
            (ts, user_id, chat_id),
        )
        await db.commit()


async def set_banned(user_id: int, chat_id: int, banned: bool) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET is_banned = ? WHERE user_id = ? AND chat_id = ?",
            (1 if banned else 0, user_id, chat_id),
        )
        await db.commit()


async def reset_user(user_id: int, chat_id: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET coins = 0, xp = 0, level = 1, messages_count = 0, "
            "last_message_ts = 0, last_daily_ts = 0, last_work_ts = 0, "
            "last_crime_ts = 0, last_rob_ts = 0, mission_messages = 0, "
            "mission_date = '', mission_claimed = 0 "
            "WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        await db.commit()


# ---------------------------------------------------------------------------
# Inventory / shop
# ---------------------------------------------------------------------------
async def add_item(user_id: int, chat_id: int, item_key: str, quantity: int = 1) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "INSERT INTO inventory (user_id, chat_id, item_key, quantity) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, chat_id, item_key) DO UPDATE SET quantity = quantity + excluded.quantity",
            (user_id, chat_id, item_key, quantity),
        )
        await db.commit()


async def get_inventory(user_id: int, chat_id: int) -> list[tuple[str, int]]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT item_key, quantity FROM inventory WHERE user_id = ? AND chat_id = ? AND quantity > 0",
            (user_id, chat_id),
        )
        return await cursor.fetchall()


# ---------------------------------------------------------------------------
# Daily missions
# ---------------------------------------------------------------------------
async def bump_mission_progress(user_id: int, chat_id: int, today: str) -> int:
    """Increments today's mission message counter, resetting it if the day changed.
    Returns the new mission_messages count."""
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT mission_date, mission_messages FROM users WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        row = await cursor.fetchone()
        mission_date, mission_messages = row if row else ("", 0)

        if mission_date != today:
            mission_messages = 0
            mission_date = today

        mission_messages += 1

        await db.execute(
            "UPDATE users SET mission_date = ?, mission_messages = ?, mission_claimed = 0 "
            "WHERE user_id = ? AND chat_id = ?",
            (mission_date, mission_messages, user_id, chat_id),
        )
        await db.commit()
        return mission_messages


async def claim_mission(user_id: int, chat_id: int) -> None:
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.execute(
            "UPDATE users SET mission_claimed = 1 WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        await db.commit()


# ---------------------------------------------------------------------------
# Achievements
# ---------------------------------------------------------------------------
async def unlock_achievement(user_id: int, chat_id: int, achievement_key: str) -> bool:
    """Returns True if newly unlocked, False if already had it."""
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT 1 FROM achievements WHERE user_id = ? AND chat_id = ? AND achievement_key = ?",
            (user_id, chat_id, achievement_key),
        )
        if await cursor.fetchone():
            return False
        await db.execute(
            "INSERT INTO achievements (user_id, chat_id, achievement_key, unlocked_at) VALUES (?, ?, ?, ?)",
            (user_id, chat_id, achievement_key, int(time.time())),
        )
        await db.commit()
        return True


async def get_achievements(user_id: int, chat_id: int) -> list[str]:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cursor = await db.execute(
            "SELECT achievement_key FROM achievements WHERE user_id = ? AND chat_id = ?",
            (user_id, chat_id),
        )
        rows = await cursor.fetchall()
        return [r[0] for r in rows]
