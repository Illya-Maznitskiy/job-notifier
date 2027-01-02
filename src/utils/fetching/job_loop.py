import asyncio
from datetime import datetime, timedelta

from logs.logger import logger
from src.config import DJINNI_INTERVAL_HOURS
from src.db.db import AsyncSessionLocal
from src.fetchers.djinni.djinni import run_fetch_and_save_jobs as fetch_djinni
from src.telegram.job_utils import alert_admin
from src.utils.fetching.fetch_orchestrator import run_all_fetchers
from src.utils.job_cleanup import delete_old_jobs
from src.utils.resources_logging import log_resources


async def job_process_loop() -> None:
    """
    Periodically runs job fetching.
    Runs every 12 hours.
    """
    sleep_hours = 12
    sleep_seconds = sleep_hours * 60 * 60

    # Initial delay to let the bot settle before first fetch
    initial_sleep = 3 * 60
    logger.info(
        f"Waiting {initial_sleep // 60} minutes before first job fetch..."
    )
    await asyncio.sleep(initial_sleep)
    logger.info("Starting first job fetch now.")

    while True:
        log_resources()
        start_time = datetime.now()
        next_run_time = start_time + timedelta(seconds=sleep_seconds)

        try:
            logger.info("-" * 60)
            logger.info(f"Job processing started at {start_time}")
            logger.info(f"Next job processing scheduled at {next_run_time}")

            await run_all_fetchers()

            async with AsyncSessionLocal() as session:
                await delete_old_jobs(session)

        except Exception as e:
            logger.warning(f"Job process failed: {e}")

        finally:
            end_time = datetime.now()
            log_resources()
            logger.info(f"Job processing finished at {end_time}")
            logger.info(f"Next job processing will be at {next_run_time}")

        await asyncio.sleep(sleep_seconds)


async def djinni_loop() -> None:
    """Fetch Djinni RSS every hour, alert admin if empty."""
    await asyncio.sleep(3 * 60)
    empty_runs = 0
    while True:
        jobs = []
        try:
            jobs = await fetch_djinni()
        except Exception as e:
            logger.warning(f"Djinni fetch failed: {e}")

        empty_runs = 0 if jobs else empty_runs + 1
        # Alert once per break, not every hour
        if empty_runs == 1:
            await alert_admin("⚠️ No jobs from djinni")

        await asyncio.sleep(DJINNI_INTERVAL_HOURS * 60 * 60)


if __name__ == "__main__":
    asyncio.run(job_process_loop())
