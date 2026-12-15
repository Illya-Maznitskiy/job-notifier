from typing import Any, Dict, List

from sqlalchemy import select

from src.db.db import AsyncSessionLocal
from src.db.models.job import Job
from src.fetchers.djinni.fetcher import enrich_jobs, fetch_rss_jobs
from src.fetchers.save_jobs import save_jobs_to_db
from logs.logger import logger


async def run_fetch_and_save_jobs() -> List[Dict[str, Any]]:
    """Fetch Djinni RSS, enrich only new jobs, save to database."""
    jobs = await fetch_rss_jobs()
    if not jobs:
        logger.info("No jobs fetched from Djinni.")
        return []

    try:
        urls = [str(j["url"]) for j in jobs]
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Job.url).where(Job.url.in_(urls))
            )
            known = {row[0] for row in result.all()}

        await enrich_jobs([j for j in jobs if j["url"] not in known])

        async with AsyncSessionLocal() as session:
            await save_jobs_to_db(jobs, session)
    except Exception as err:
        logger.exception(f"Error saving Djinni jobs: {err}")
        return []

    logger.info(f"Djinni done: {len(jobs)} jobs, {len(known)} already known")
    return jobs
