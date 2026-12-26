import asyncio
from typing import Tuple

from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from sqlalchemy import select

from logs.logger import logger
from src.db.db import AsyncSessionLocal
from src.db.models import User
from src.telegram.bot_config import bot

PAUSE_SECONDS = 0.1  # ~10 msgs/sec, under Telegram's 30/sec limit


async def send_one(telegram_id: int, text: str) -> None:
    """Send text to one user, retry once on rate limit."""
    try:
        await bot.send_message(telegram_id, text)
    except TelegramRetryAfter as e:
        await asyncio.sleep(e.retry_after)
        await bot.send_message(telegram_id, text)


async def broadcast(text: str) -> Tuple[int, int]:
    """Send text to all users, return sent and failed counts."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User.telegram_id))
        telegram_ids = result.scalars().all()

    sent, failed = 0, 0
    for telegram_id in telegram_ids:
        try:
            await send_one(telegram_id, text)
            sent += 1
        except TelegramForbiddenError:
            failed += 1  # user blocked the bot
        except Exception as e:
            failed += 1
            logger.warning(f"Broadcast to {telegram_id} failed: {e}")
        await asyncio.sleep(PAUSE_SECONDS)

    logger.info(f"Broadcast done: sent {sent}, failed {failed}")
    return sent, failed
