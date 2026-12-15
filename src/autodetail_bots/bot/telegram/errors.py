import logging

from aiogram import Router
from aiogram.types import ErrorEvent

logger = logging.getLogger(__name__)

router = Router()

ERROR_TEXT = "Что-то пошло не так. Попробуй ещё раз или начни сначала командой /start."


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    """Любая необработанная ошибка в хендлере: пишем в лог и вежливо отвечаем пользователю."""
    logger.error("Необработанная ошибка в хендлере", exc_info=event.exception)

    update = event.update
    try:
        if update.callback_query is not None:
            await update.callback_query.answer(ERROR_TEXT, show_alert=True)
        elif update.message is not None:
            await update.message.answer(ERROR_TEXT)
    except Exception:
        logger.exception("Не удалось отправить пользователю сообщение об ошибке")
    return True  # ошибка обработана, бот продолжает работать
