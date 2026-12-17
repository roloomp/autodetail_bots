"""Общие мелочи хендлеров: ответ на нажатие, редактирование сообщения, выход из ввода года."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, TelegramObject

STALE_TEXT = "Эта кнопка устарела. Отправь /start или напиши название запчасти."


# Старые сообщения Telegram присылает как InaccessibleMessage: их нельзя изменить, такие нажатия уходят в stale.py
def has_message(callback: CallbackQuery) -> bool:
    return isinstance(callback.message, Message)


async def answer(callback: CallbackQuery, text: str | None = None, alert: bool = False) -> None:
    try:
        await callback.answer(text, show_alert=alert)
    except TelegramBadRequest as error:
        # нажатие пролежало в очереди, пока бот не работал: отвечать уже нечему, но экран обновить можно
        if "query is too old" not in error.message:
            raise


async def edit(message: Message, text: str, markup: InlineKeyboardMarkup | None = None) -> None:
    try:
        await message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as error:
        # двойное нажатие: на экране уже то, что нужно
        if "message is not modified" not in error.message:
            raise


class LeaveFormMiddleware(BaseMiddleware):
    """Пользователь нажал кнопку другого раздела: больше не ждём от него год выпуска."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        await data["state"].set_state(None)
        return await handler(event, data)
