import asyncio
import re
from datetime import datetime, timezone
from typing import List, Tuple

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import SCORE_THRESHOLD
from src.db.crud.user_filtered_jobs import create_user_filtered_jobs
from src.db.crud.user_keyword import get_user_all_keywords
from src.db.models.job import Job
from src.db.models.user_filtered_job import UserFilteredJob
from src.db.models.user_region import UserRegion
from logs.logger import logger
from src.telegram.bot_config import MAX_FILTERED_JOBS

REGION_MAP = {
    "robota_ua": "Ukraine",
    "djinni": "Ukraine",
    "dou": "Ukraine",
    "justjoin": "Poland",
    "nofluff": "Poland",
    "pracuj": "Poland",
    "bulldog": "Poland",
    "jooble": "All",
}


def score_job(job: Job, keyword_weights: dict[str, int]) -> int:
    """Score job based on keyword relevance."""
    try:
        title = (job.title or "").lower()
        skills = job.skills or ""
        if isinstance(skills, list):
            skills = " ".join(skills).lower()
        else:
            skills = skills.lower()

        score = 0
        for keyword, weight in keyword_weights.items():
            if keyword in title:
                score += weight
            elif keyword in skills:
                score += weight // 2

        return score
    except Exception as e:
        logger.warning(
            f"Failed to score job '{getattr(job, 'title', None)}': {e}"
        )
        return 0


async def filter_jobs_for_user(
    session: AsyncSession, user_id: int, telegram_id: int, jobs: List[Job]
) -> List[Tuple[Job, int]]:
    """Filter jobs for a user and compute scores."""
    try:
        logger.info("-" * 60)
        keywords_list = await get_user_all_keywords(session, user_id)
        keyword_weights: dict[str, int] = {
            kw.keyword.lower(): kw.weight for kw in keywords_list
        }
        if not keyword_weights:
            logger.info(
                f"No keywords for user {telegram_id}, skipping job filtering"
            )
            return []

        for kw in keywords_list:
            for k in re.split(r"[, ]+", kw.keyword):
                k_clean = k.strip().lower()
                if k_clean:
                    keyword_weights[k_clean] = kw.weight
                    logger.info(
                        f"Filtering keyword '{k_clean}' "
                        f"with weight {kw.weight} "
                        f"for user {telegram_id}"
                    )
        logger.info(
            f"Fetched keywords for user {telegram_id}: {keyword_weights}"
        )

        scored_jobs: List[Tuple[Job, int]] = []
        now = datetime.now(timezone.utc)
        for job in jobs:
            if job.archived_at and job.archived_at <= now:
                continue

            score = score_job(job, keyword_weights)
            if score > SCORE_THRESHOLD:
                scored_jobs.append((job, score))

        # sort by score descending
        scored_jobs.sort(key=lambda x: x[1], reverse=True)
        scored_jobs = scored_jobs[:MAX_FILTERED_JOBS]
        if not scored_jobs:
            logger.info(
                f"No jobs for user {telegram_id}, skipping job filtering"
            )
            return []
        logger.info(f"Found {len(scored_jobs)} jobs for user {telegram_id}")
        return scored_jobs
    except Exception as e:
        logger.warning(f"Failed to filter jobs for user {telegram_id}: {e}")
        return []


async def refresh_user_jobs(
    session: AsyncSession, user_id: int, telegram_id: int, jobs: List[Job]
) -> List[Tuple[Job, int]]:
    """Filter jobs by region and keywords, save for browsing."""
    result = await session.execute(
        select(UserRegion.region).where(UserRegion.user_id == user_id)
    )
    region = result.scalar()  # None if not set

    # URL-based region filtering
    if region and region != "all":
        allowed = [key for key, reg in REGION_MAP.items() if reg == region]
        jobs = [j for j in jobs if any(key in j.url for key in allowed)]

    filtered_jobs = await filter_jobs_for_user(
        session, user_id, telegram_id, jobs
    )
    if not filtered_jobs:
        return []

    # Replace old filtered jobs with new ones
    await session.execute(
        delete(UserFilteredJob).where(UserFilteredJob.user_id == user_id)
    )
    entries = [
        UserFilteredJob(user_id=user_id, job_id=job.id, score=score)
        for job, score in filtered_jobs
    ]
    await create_user_filtered_jobs(session, entries)
    return filtered_jobs


async def main() -> None:
    """Run a mock job scoring example."""
    try:
        # Mock a job (use Job ORM object, not dict)
        job = Job(
            id=1,
            title="Python Developer",
            company="ABC",
            skills=["python"],
            url="https://...",
        )

        jobs = [job]

        # Mock user keywords instead of fetching from DB
        keyword_weights = {"python": 10}

        # Filter jobs using mocked ORM object
        filtered_jobs = []
        for job in jobs:
            score = score_job(job, keyword_weights)
            if score > SCORE_THRESHOLD:
                filtered_jobs.append((job, score))

        print(filtered_jobs)
    except Exception as e:
        logger.warning(f"Failed in mock main: {e}")


if __name__ == "__main__":
    asyncio.run(main())
