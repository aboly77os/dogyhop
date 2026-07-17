"""
main.py
DogyHop bot entrypoint.

Router registration order matters:
1. common  -> /start, /help (work everywhere) + private-chat fallback
2. economy, profile, shop, games, admin -> all group-only (each router
   filters its own chat type), safe to register in any order relative
   to one another.
"""

import asyncio 
import socket
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import config
import database as db
from handlers import admin, common, economy, games, profile, shop

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("dogyhop")


async def main() -> None:
    await db.init_db()

    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    dp.include_router(common.router)
    dp.include_router(economy.router)
    dp.include_router(profile.router)
    dp.include_router(shop.router)
    dp.include_router(games.router)
    dp.include_router(admin.router)

    logger.info("DogyHop is starting...")
              # await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
     asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
     try:
       
        asyncio.run(main())
     except KeyboardInterrupt:
        logger.info("DogyHop stopped.")
