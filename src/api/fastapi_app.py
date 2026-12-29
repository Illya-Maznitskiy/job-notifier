import asyncio
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
import uvicorn

from logs.logger import logger
from src.api.notifications_scheduler import notify_at_10am_daily
from src.db.db import AsyncSessionLocal
from src.telegram import telegram_bot
from src.telegram.telegram_bot import start_bot
from src.utils.fetching.job_loop import djinni_loop, job_process_loop
from src.utils.resources_logging import log_resources

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


async def ping_db() -> None:
    """Run a trivial query to check DB."""
    async with AsyncSessionLocal() as session:
        await session.execute(select(1))


@app.api_route("/healthz", methods=["GET", "HEAD"])
async def health_check(request: Request) -> JSONResponse:
    """Return 200 if bot and DB work, else 503."""
    if request.state.bot_task.done():
        return JSONResponse({"status": "bot stopped"}, status_code=503)
    if not telegram_bot.bot_up:
        return JSONResponse({"status": "bot down"}, status_code=503)
    try:
        await asyncio.wait_for(ping_db(), timeout=3)
    except Exception as e:
        logger.warning(f"Health check DB failed: {type(e).__name__}")
        return JSONResponse({"status": "db down"}, status_code=503)
    return JSONResponse({"status": "ok"})


async def log_memory_periodically() -> None:
    """Log memory usage every 15 minutes."""
    while True:
        log_resources()
        await asyncio.sleep(15 * 60)


@asynccontextmanager
async def lifespan(_fastapi_app: FastAPI) -> AsyncIterator[dict]:
    """Start background jobs and Telegram bot."""
    logger.info("-" * 60)
    logger.info("Starting memory logging process")
    asyncio.create_task(log_memory_periodically())

    logger.info("Starting background job loop")
    asyncio.create_task(job_process_loop())

    logger.info("Starting hourly Djinni loop")
    asyncio.create_task(djinni_loop())

    logger.info("Starting daily notifications at 10 AM UTC")
    asyncio.create_task(notify_at_10am_daily())

    logger.info("Starting Telegram bot")
    bot_task = asyncio.create_task(start_bot())

    # Available in endpoints as request.state.bot_task
    yield {"bot_task": bot_task}

    logger.info("Stopping background jobs and Telegram bot")


app.router.lifespan_context = lifespan


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
