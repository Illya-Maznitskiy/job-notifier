import asyncio
import json
import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Union

import httpx

from src.config import DJINNI_MAX_JOBS, DJINNI_URL
from logs.logger import logger
from src.utils.fetching.anti_block import get_random_user_agent, random_wait

Job = Dict[str, Union[str, List[str]]]

LD_JSON = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>', re.S
)
CONCURRENCY = 3


def make_client() -> httpx.AsyncClient:
    """Create HTTP client with random user agent."""
    return httpx.AsyncClient(
        headers={"User-Agent": get_random_user_agent()}, timeout=30
    )


def parse_rss(xml_text: str) -> List[Job]:
    """Parse Djinni RSS items into job dicts."""
    jobs: List[Job] = []
    for item in ET.fromstring(xml_text).iter("item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not title or not url:
            continue
        skills = [
            c.text.strip() for c in item.findall("category") if c.text
        ]
        job: Job = {"title": title, "url": url, "company": "unknown"}
        if skills:
            job["skills"] = skills
        jobs.append(job)
    return jobs


def parse_job_page(html: str) -> Dict[str, str]:
    """Extract company and countries from JobPosting."""
    for block in LD_JSON.findall(html):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue

        info: Dict[str, str] = {}
        org = data.get("hiringOrganization")  # dict or plain string
        company = org.get("name") if isinstance(org, dict) else org
        if isinstance(company, str) and company.strip():
            info["company"] = company.strip()

        areas = data.get("applicantLocationRequirements") or []
        if isinstance(areas, dict):
            areas = [areas]
        countries = [
            a["address"].get("addressCountry")
            for a in areas
            if isinstance(a, dict) and isinstance(a.get("address"), dict)
        ]
        countries = [c for c in countries if isinstance(c, str) and c]
        if countries:
            info["location"] = ", ".join(countries)
        return info
    return {}


async def fetch_rss_jobs() -> List[Job]:
    """Fetch the newest Djinni jobs from RSS feed."""
    logger.info("-" * 60)
    logger.info(f"Fetching Djinni RSS: {DJINNI_URL}")
    try:
        async with make_client() as client:
            response = await client.get(DJINNI_URL)
            response.raise_for_status()
        jobs = parse_rss(response.text)[:DJINNI_MAX_JOBS]
    except (httpx.HTTPError, ET.ParseError) as e:
        logger.error(f"Error fetching Djinni RSS: {e}")
        return []
    logger.info(f"Djinni RSS jobs: {len(jobs)}")
    return jobs


async def enrich_job(
    client: httpx.AsyncClient, job: Job, sem: asyncio.Semaphore
) -> None:
    """Add company and location from the job page."""
    async with sem:
        try:
            response = await client.get(str(job["url"]))
            response.raise_for_status()
            job.update(parse_job_page(response.text))
        except Exception as e:
            logger.warning(f"Djinni job page failed {job['url']}: {e}")
        await random_wait(0.5, 1.5)


async def enrich_jobs(jobs: List[Job]) -> None:
    """Enrich jobs in place from their job pages."""
    if not jobs:
        return
    logger.info(f"Enriching {len(jobs)} Djinni jobs from job pages")
    sem = asyncio.Semaphore(CONCURRENCY)
    async with make_client() as client:
        await asyncio.gather(*(enrich_job(client, j, sem) for j in jobs))
