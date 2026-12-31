import asyncio
from typing import Any, Awaitable, Callable

from aiogram.types import Message

from logs.logger import logger
from src.telegram.bot_config import dp, bot
from src.telegram.job_utils import notify_admin_startup

# THIS IMPORT IS CRITICAL to register command handlers!
import src.telegram.commands.start_vacancy  # noqa: F401
import src.telegram.commands.admin  # noqa: F401
import src.telegram.commands.keywords.add_keywords  # noqa: F401
import src.telegram.commands.keywords.list_keywords  # noqa: F401
import src.telegram.commands.keywords.remove_keywords  # noqa: F401
import src.telegram.commands.refresh  # noqa: F401
import src.telegram.random_text  # noqa: F401
import src.telegram.commands.feedback  # noqa: F401
import src.telegram.commands.region  # noqa: F401
from src.utils.resources_logging import log_resources


RETRY_SECONDS = 60
bot_up: bool = False  # True once Telegram answered, read by /healthz


@dp.message.outer_middleware()
async def clear_state_on_command(
    handler: Callable[[Message, dict], Awaitable[Any]],
    message: Message,
    data: dict[str, Any],
) -> Any:
    """Clear waiting state so any command gets answered."""
    if message.text and message.text.startswith("/"):
        await data["state"].clear()
        data["raw_state"] = None
    return await handler(message, data)


async def start_bot() -> None:
    """Start Telegram bot polling, retry forever on errors."""
    global bot_up
    logger.info("-" * 60)
    log_resources()
    logger.info("Starting bot...")

    try:
        while True:
            try:
                await bot.get_me()
                bot_up = True
                await notify_admin_startup()
                log_resources()
                await dp.start_polling(bot)
                break

            except Exception as err:
                bot_up = False
                logger.exception(
                    f"Bot crashed: {err}, retry in {RETRY_SECONDS}s"
                )
                await asyncio.sleep(RETRY_SECONDS)
    finally:
        logger.info("Bot stopped.")


if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except Exception as e:
        logger.exception(f"Unhandled error in start_bot(): {e}")
