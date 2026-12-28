from typing import List, Dict, Any

from playwright.async_api import Page, Error as PlaywrightError

from logs.logger import logger
from src.config import JUST_JOIN_MAX_JOBS, JUST_JOIN_URL
from src.utils.fetching.anti_block import random_wait


async def fetch_all_pages(page: Page) -> List[Dict[str, Any]]:
    """Open numbered pages and collect job offers."""
    from src.fetchers.justjoin.fetcher import parse_job_offer

    results: List[Dict[str, Any]] = []
    seen_urls = set()
    page_num = 1

    try:
        while len(results) < JUST_JOIN_MAX_JOBS:
            if page_num > 1:
                await random_wait()  # real request, be polite
                await page.goto(f"{JUST_JOIN_URL}page={page_num}")
                await page.wait_for_selector("a.offer-card", timeout=30000)

            new_count = 0
            for offer in await page.query_selector_all("a.offer-card"):
                if len(results) >= JUST_JOIN_MAX_JOBS:
                    break
                job_data = await parse_job_offer(offer)
                if job_data["url"] and job_data["url"] not in seen_urls:
                    seen_urls.add(job_data["url"])
                    results.append(job_data)
                    new_count += 1

            logger.info(f"justjoin page {page_num}: {new_count} new jobs")
            if not new_count:
                break
            page_num += 1

    except PlaywrightError as e:
        logger.error(f"Playwright error on page {page_num}: {e}")

    return results
