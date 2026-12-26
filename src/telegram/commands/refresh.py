from datetime import date

from aiogram import types
from sqlalchemy import select

from src.db.crud.user_keyword import get_user_all_keywords
from src.db.db import AsyncSessionLocal
from src.db.models.job import Job
from src.db.models.user_filtered_job import UserFilteredJob
from src.db.models.user_job import UserJob
from logs.logger import logger
from src.telegram.bot_config import dp
from aiogram.filters import Command

from src.telegram.job_utils import get_or_create_user
from src.utils.telegram.job_filter import refresh_user_jobs


MAX_REFRESH_PER_DAY = 10


@dp.message(Command("refresh"))
async def refresh_jobs(message: types.Message) -> None:
    """Filter and save jobs for user browsing."""
    telegram_id = message.from_user.id

    logger.info("-" * 60)
    logger.info(f"Refreshing jobs for user: {telegram_id}")

    try:
        async with AsyncSessionLocal() as session:
            user = await get_or_create_user(
                session, telegram_id, message.from_user.username
            )
            if not user:
                logger.error(
                    f"User {telegram_id} not created or fetched. "
                    f"Aborting refresh."
                )
                await message.answer(
                    "Couldn’t load your profile. Try again later 🫠"
                )
                return
            user_id = user.id

            logger.info(
                f"User {telegram_id} refresh count: "
                f"{user.refresh_count}/{MAX_REFRESH_PER_DAY}"
            )

            today = date.today()
            if user.last_reset_date != today:
                user.refresh_count = 0
                user.vacancies_count = 0
                user.last_reset_date = today
                await session.commit()
                logger.info(
                    f"User {telegram_id} daily counters reset for {today}"
                )

            if user.refresh_count >= MAX_REFRESH_PER_DAY:
                await message.answer(
                    f"Yo 😬 You've reached your daily refresh limit "
                    f"({MAX_REFRESH_PER_DAY})"
                )
                await message.answer("Support the bot for future upgrades ⚡")
                return

            if not await get_user_all_keywords(session, user_id):
                await message.answer(
                    "You have no keywords set 😬\nUse /add to add some 😇"
                )
                logger.info(
                    f"No keywords for user {telegram_id}, "
                    f"skipping job filtering"
                )
                return

            user.refresh_count += 1

            await message.answer("⏳ Filtering jobs, please wait…")

            # Saved and seen jobs before refresh, to count new ones
            old_ids = set(
                await session.scalars(
                    select(UserFilteredJob.job_id).where(
                        UserFilteredJob.user_id == user_id
                    )
                )
            )
            seen_ids = set(
                await session.scalars(
                    select(UserJob.job_id).where(UserJob.user_id == user_id)
                )
            )

            jobs = list((await session.execute(select(Job))).scalars())
            filtered_jobs = await refresh_user_jobs(
                session, user_id, telegram_id, jobs
            )
            if not filtered_jobs:
                logger.info(f"Sending no jobs message to user {telegram_id}")
                keywords = await get_user_all_keywords(session, user_id)
                reply = "No jobs found for your keywords 🥲"
                for kw in keywords:
                    reply += f"\n• {kw.keyword} ({kw.weight})"
                await message.answer(reply)

                await message.answer(
                    "Try other keywords /add, "
                    "or report issues via /feedback 🐞"
                )

                logger.info(
                    f"No jobs found for user {telegram_id} with keywords "
                    f"{[kw.keyword for kw in keywords]}"
                )
                return

            job_ids = {job.id for job, _ in filtered_jobs}
            unseen_ids = job_ids - seen_ids
            new_count = len(unseen_ids - old_ids)
            left = len(unseen_ids)
            logger.info(f"User {telegram_id}: {new_count} new, {left} to see")

            if new_count:
                reply = f"✅ {new_count} new jobs, {left} to see. Use /vacancy"
            elif left:
                reply = f"No new jobs, but {left} to see 👀 Use /vacancy"
            else:
                reply = "You've seen all jobs 😴 Try more keywords: /add"
            await message.answer(reply)

    except Exception as e:
        logger.error(f"Error refreshing jobs for user {telegram_id}: {e}")
        await message.answer("Failed refreshing jobs. Try again later 🫠")
