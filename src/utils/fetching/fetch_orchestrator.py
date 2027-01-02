import asyncio
import time

from src.fetchers.justjoin.justjoin import (
    run_fetch_and_save_jobs as fetch_justjoin,
)
from src.fetchers.nofluff.nofluff import (
    run_fetch_and_save_jobs as fetch_nofluff,
)
from src.fetchers.pracuj.pracuj import run_fetch_and_save_jobs as fetch_pracuj
from src.fetchers.dou.dou import run_fetch_and_save_jobs as fetch_dou
from src.fetchers.bulldog.bulldog import (
    run_fetch_and_save_jobs as fetch_bulldog,
)
# from src.fetchers.robota_ua.robota_ua import (
#     run_fetch_and_save_jobs as fetch_robota_ua,
# )
from src.fetchers.jooble.jooble import run_fetch_and_save_jobs as fetch_jooble
from logs.logger import logger
from src.telegram.job_utils import alert_admin
from src.utils.resources_logging import log_resources


FETCHERS = {
    "justjoin": fetch_justjoin,
    # djinni runs hourly in djinni_loop (RSS keeps only newest 100)
    "nofluff": fetch_nofluff,
    "pracuj": fetch_pracuj,
    "dou": fetch_dou,
    "bulldog": fetch_bulldog,
    # stop for now because of the blocking issue
    # "robota_ua": fetch_robota_ua,
    "jooble": fetch_jooble,
}


async def run_all_fetchers() -> list[dict]:
    """
    Runs all job fetchers and combines their results.
    """
    all_jobs = []
    summary = []
    empty = []

    for name, fetcher in FETCHERS.items():
        logger.info("-" * 60)
        log_resources()
        logger.info(f"Fetching jobs from {name}...")
        start = time.monotonic()
        count = 0
        try:
            jobs = await fetcher() or []  # some fetchers return None
            all_jobs.extend(jobs)
            count = len(jobs)
        except Exception as e:
            logger.error(f"Error fetching from {name}: {e}", exc_info=True)
        finally:
            log_resources()
        seconds = round(time.monotonic() - start)
        icon = "✅" if count else "❌"
        summary.append(f"{icon} {name}: {count} jobs, {seconds}s")
        if not count:
            empty.append(name)

    logger.info("Fetch summary:\n" + "\n".join(summary))
    logger.info(f"Total jobs fetched: {len(all_jobs)}")

    if empty:
        await alert_admin(
            f"⚠️ No jobs from: {', '.join(empty)}\n\n" + "\n".join(summary)
        )

    return all_jobs


if __name__ == "__main__":
    asyncio.run(run_all_fetchers())
