"""
utils/cooldown.py
Lightweight in-memory cooldown tracker for the message-reward anti-spam system.
This does NOT need to be persisted to the database — it only prevents rapid
farming within a single bot runtime, and a restart resetting it is harmless.
"""

import time

# (user_id, chat_id) -> last rewarded timestamp
_last_reward: dict[tuple[int, int], float] = {}


def is_on_cooldown(user_id: int, chat_id: int, cooldown_seconds: int) -> bool:
    key = (user_id, chat_id)
    last = _last_reward.get(key, 0)
    return (time.time() - last) < cooldown_seconds


def update_cooldown(user_id: int, chat_id: int) -> None:
    _last_reward[(user_id, chat_id)] = time.time()
