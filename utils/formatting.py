"""
utils/formatting.py
Shared formatting helpers used across handlers, so messages stay consistent.
"""

import config


def coin(amount: int) -> str:
    return f"{amount:,} {config.CURRENCY_EMOJI} {config.CURRENCY_NAME}"


def mention(user_id: int, name: str) -> str:
    # HTML mention, escape-safe for simple names (Telegram handles most cases)
    safe_name = name.replace("<", "").replace(">", "")
    return f'<a href="tg://user?id={user_id}">{safe_name}</a>'


def progress_bar(current: int, total: int, length: int = 10) -> str:
    if total <= 0:
        total = 1
    filled = min(length, int(length * current / total))
    return "█" * filled + "░" * (length - filled)
