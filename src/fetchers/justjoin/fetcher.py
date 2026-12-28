import asyncio
import re
from typing import Tuple, Dict, Any, List

from playwright.async_api import (
    async_playwright,
    Browser,
    Page,
    ElementHandle,
    Playwright,
    ViewportSize,
)
from playwright.async_api import (
    TimeoutError as PlaywrightTimeoutError,
    Error as PlaywrightError,
)

from src.config import JUST_JOIN_HEADLESS, JUST_JOIN_URL
from src.fetchers.justjoin.pagination import fetch_all_pages
from logs.logger import logger
from src.utils.fetching.anti_block import get_random_user_agent

from src.utils.fetching.fetcher_optimization import block_resources
from src.utils.resources_logging import log_resources


async def setup_page(playwright: Playwright, url: str) -> Tuple[Browser, Page]:
    """Launch browser, open page, handle cookies, and wait for offers."""
    logger.info("-" * 60)
    logger.info("Starting setup page")

    try:
        browser: Browser = await playwright.chromium.launch(
            headless=JUST_JOIN_HEADLESS
        )
        log_resources()

        # Random User-Agent
        ua = get_random_user_agent()
        logger.info(f"User-agent: {ua}")
        page = await browser.new_page(
            viewport=ViewportSize(width=600, height=400), user_agent=ua
        )
        await page.route("**/*", block_resources)
        await page.goto(url)
        log_resources()

        try:
            await page.click("#cookiescript_reject", timeout=60000)
            logger.info("Cookie consent rejected.")
        except PlaywrightTimeoutError:
            logger.debug("No cookie popup found or already handled.")

        await page.wait_for_selector("a.offer-card", timeout=60000)
        return browser, page

    except Exception as err:
        logger.error(f"Error setting up page: {err}")
        raise


async def text_of(card: ElementHandle, selector: str) -> str | None:
    """Return stripped text of first match, or None."""
    el = await card.query_selector(selector)
    text = await el.text_content() if el else None
    return text.strip() if text else None


def parse_salary(
    amount: str | None, unit: str | None
) -> Tuple[str | None, str | None]:
    """Turn '10 397 - 15 803', 'PLN/month' into average and currency."""
    digits = re.sub(r"\s", "", amount or "")  # "10 397" uses nbsp
    numbers = [int(n) for n in re.findall(r"\d+", digits)]
    if not numbers:
        return None, None
    currency = unit.split("/")[0] if unit else None
    return str(sum(numbers) // len(numbers)), currency


async def parse_job_offer(offer: ElementHandle) -> Dict[str, Any]:
    """Extract job details from the card around an offer link."""
    card = await offer.query_selector("xpath=..")  # div.oc-container
    salary, currency = parse_salary(
        await text_of(card, "span.oc-salary-amount"),
        await text_of(card, "span.oc-salary-unit"),
    )
    skill_els = await card.query_selector_all("div.oc-skill")
    skills = await asyncio.gather(*[s.text_content() for s in skill_els])

    return {
        "title": await text_of(card, "h3.oc-title") or "Unknown",
        "url": await offer.get_attribute("href"),  # already absolute
        "company": await text_of(card, ".oc-company-meta p") or "Unknown",
        "salary": salary,
        "currency": currency,
        "location": await text_of(card, ".oc-meta-text.oc-ellipsis"),
        "skills": [s.strip() for s in skills if s and s.strip()],
    }


async def fetch_jobs() -> List[Dict[str, Any]]:
    """
    Launch browser and scrape job offers from target URL asynchronously.
    """
    url = JUST_JOIN_URL

    logger.info("-" * 60)
    logger.info(f"Starting fetch_jobs for URL: {url}")
    log_resources()

    try:
        async with async_playwright() as p:
            browser, page = await setup_page(p, url)
            log_resources()

            results = await fetch_all_pages(page)
            log_resources()

            await browser.close()
            logger.info("Browser closed. Finished fetching jobs.")
            log_resources()
            return results

    except PlaywrightTimeoutError as timeout_err:
        logger.error(f"Timeout while fetching jobs: {timeout_err}")
        return []
    except PlaywrightError as pw_err:
        logger.error(f"Playwright error: {pw_err}")
        return []
