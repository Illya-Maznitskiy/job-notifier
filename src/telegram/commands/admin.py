from aiogram.filters import Command, CommandObject
from aiogram import types


from logs.logger import logger
from src.telegram.bot_config import (
    dp,
    bot,
)
from src.telegram.job_utils import ADMIN_ID
from src.utils.telegram.broadcast import broadcast


@dp.message(Command("stop"))
async def cmd_stop(message: types.Message) -> None:
    """Stop the bot if user is admin."""
    logger.info("-" * 60)
    user_id = str(message.from_user.id)

    if user_id != ADMIN_ID:
        logger.warning(f"Unauthorized stop attempt by user {user_id}")
        return

    logger.info(f"Admin {user_id} requested bot shutdown.")
    await message.answer("Bot is shutting down...")
    try:
        await bot.session.close()
        await dp.stop_polling()
    except Exception as e:
        logger.error(f"Error shutting down bot: {e}")


@dp.message(Command("broadcast"))
async def cmd_broadcast(
    message: types.Message, command: CommandObject
) -> None:
    """Send a message to all users if user is admin.

    Example: /broadcast Bot updated! Up to 30 jobs a day now 🚀
    """
    user_id = str(message.from_user.id)
    if user_id != ADMIN_ID:
        logger.warning(f"Unauthorized broadcast attempt by user {user_id}")
        return

    if not command.args:
        await message.answer("Usage: /broadcast <text>")
        return

    await message.answer("Broadcast started...")
    sent, failed = await broadcast(command.args)
    await message.answer(f"Sent {sent}, failed {failed} ✅")
