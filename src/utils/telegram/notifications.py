import random
from datetime import date

from aiogram.exceptions import TelegramForbiddenError
from sqlalchemy import select

from logs.logger import logger
from src.db.db import AsyncSessionLocal
from src.db.models import User
from src.telegram.bot_config import (
    bot,
    NOTIFICATION_MESSAGES,
    NOTIFICATION_GIFS,
)


async def send_notification(user: User) -> None:
    """Helper function for sending notification."""
    try:
        telegram_id = user.telegram_id
        msg = random.choice(NOTIFICATION_MESSAGES)
        media = random.choice(NOTIFICATION_GIFS)

        await bot.send_animation(
            chat_id=telegram_id,
            animation=media,
            caption=msg,
        )

        user.last_notification_date = date.today()
        logger.info(f"Notification sent to user {telegram_id}")
    except TelegramForbiddenError:
        # Stops daily retries; blocked user then follows inactivity rules
        user.last_notification_date = date.today()
        logger.info(f"User {user.telegram_id} blocked the bot, skipped")
    except Exception as e:
        logger.error(f"Failed sending notification: {e}")


async def notify_inactive_users() -> None:
    """Notify without notification and inactive users for period of days."""
    today = date.today()

    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User))
            users = result.scalars().all()

            for user in users:
                days_inactive = (today - user.last_reset_date).days

                if not user.last_notification_date:
                    await send_notification(user)

                elif user.last_notification_date < date.today():
                    # check if user was active at least last days
                    if days_inactive < 3:
                        await send_notification(user)

                    # one time notification for other inactive users
                    elif days_inactive == 7:
                        await send_notification(user)

                    elif days_inactive == 30:
                        await send_notification(user)

            await session.commit()
    except Exception as e:
        logger.error(f"DB or session error: {e}")
