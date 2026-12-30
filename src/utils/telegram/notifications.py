import random
from datetime import date

from aiogram.exceptions import TelegramForbiddenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from logs.logger import logger
from src.db.db import AsyncSessionLocal
from src.db.models import Job, User, UserFilteredJob, UserJob
from src.db.crud.user_keyword import get_user_all_keywords
from src.telegram.bot_config import (
    bot,
    NOTIFICATION_MESSAGES,
    NOTIFICATION_GIFS,
)
from src.utils.telegram.job_filter import refresh_user_jobs


async def count_jobs(
    session: AsyncSession, user: User, jobs: list[Job]
) -> tuple[int, int]:
    """Refresh user's jobs, return new and unseen counts."""
    old_ids = set(await session.scalars(
        select(UserFilteredJob.job_id)
        .where(UserFilteredJob.user_id == user.id)
    ))
    seen_ids = set(await session.scalars(
        select(UserJob.job_id).where(UserJob.user_id == user.id)
    ))
    filtered = await refresh_user_jobs(
        session, user.id, user.telegram_id, jobs
    )
    unseen = {job.id for job, _ in filtered} - seen_ids
    return len(unseen - old_ids), len(unseen)


async def send_notification(
    session: AsyncSession, user: User, jobs: list[Job]
) -> None:
    """Helper function for sending notification."""
    try:
        telegram_id = user.telegram_id
        new_count, left = await count_jobs(session, user, jobs)
        logger.info(f"User {telegram_id}: {new_count} new, {left} to see")

        if new_count:
            keywords = await get_user_all_keywords(session, user.id)
            names = ", ".join(kw.keyword for kw in keywords)
            msg = random.choice(NOTIFICATION_MESSAGES).format(
                count=new_count, keywords=names
            )
        elif left:
            msg = f"No new jobs today, but {left} waiting 👀 /vacancy"
        else:
            msg = "No new jobs today. Try more keywords with /add 😉"

        await bot.send_animation(
            chat_id=telegram_id,
            animation=random.choice(NOTIFICATION_GIFS),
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
            # Load once, shared by all users
            jobs = list((await session.execute(select(Job))).scalars())

            for user in users:
                days_inactive = (today - user.last_reset_date).days

                if not user.last_notification_date:
                    await send_notification(session, user, jobs)

                elif user.last_notification_date < date.today():
                    # check if user was active at least last days
                    if days_inactive < 3:
                        await send_notification(session, user, jobs)

                    # one time notification for other inactive users
                    elif days_inactive == 7:
                        await send_notification(session, user, jobs)

                    elif days_inactive == 30:
                        await send_notification(session, user, jobs)

            await session.commit()
    except Exception as e:
        logger.error(f"DB or session error: {e}")
