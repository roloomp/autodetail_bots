from aiogram import F, Router
from aiogram.types import CallbackQuery

from autodetail_bots.bot.telegram.common import STALE_TEXT, answer
from autodetail_bots.bot.telegram.keyboards import NOOP

router = Router()  # подключается последним: сюда попадает всё, что не разобрали остальные


@router.callback_query(F.data == NOOP)
async def page_number(callback: CallbackQuery) -> None:
    await answer(callback)


@router.callback_query()
async def stale_button(callback: CallbackQuery) -> None:
    """Кнопки прошлых версий бота, испорченные данные, слишком старые сообщения."""
    await answer(callback, STALE_TEXT, alert=True)
