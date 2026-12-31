from typing import List, Dict

from playwright.async_api import Page, ViewportSize
from playwright.async_api import Error as PlaywrightError

from logs.logger import logger
from src.utils.fetching.anti_block import get_random_user_agent, random_wait
from src.utils.fetching.fetcher_optimization import block_pracuj_resources


async def paginate_jobs(
    page: Page, url: str, max_jobs: int
) -> List[Dict[str, str]]:
    """Fetch jobs page by page via ?pn=N, up to max_jobs."""
    # fix circular import
    from src.fetchers.pracuj.fetcher import fetch_jobs_on_page

    all_jobs: List[Dict[str, str]] = []
    seen_urls: set[str] = set()
    page_number = 1

    while True:
        # Jobs limit
        if len(all_jobs) >= max_jobs:
            logger.info(
                f"Reached max job count of {max_jobs}, stopping pagination."
            )
            break

        jobs_on_page = await fetch_jobs_on_page(page)
        # Only known jobs means we're past the last page
        new_jobs = [j for j in jobs_on_page if j["url"] not in seen_urls]
        if not new_jobs:
            logger.info("No new jobs on page, ending pagination.")
            break
        seen_urls.update(j["url"] for j in new_jobs)
        all_jobs.extend(new_jobs)
        logger.info(
            f"Collected {len(all_jobs)} jobs so far after page {page_number}."
        )

        # Anti-block delay
        await random_wait(0.5, 10.0)

        page_number += 1
        try:
            # Same session gets Cloudflare 403 on page 2, so start fresh
            browser = page.context.browser
            await page.context.close()
            page = await browser.new_page(
                viewport=ViewportSize(width=600, height=400),
                user_agent=get_random_user_agent(),
            )
            await block_pracuj_resources(page)
            await page.goto(f"{url}?pn={page_number}")
            await page.wait_for_selector(
                "div[data-test='positioned-offer'], div["
                "data-test='default-offer']",
                timeout=10000,
            )
        except PlaywrightError:
            logger.info(f"No page {page_number}, ending pagination.")
            break

    return all_jobs
