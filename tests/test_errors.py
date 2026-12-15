import asyncio
import logging
from datetime import datetime
from typing import Any

from aiogram.types import CallbackQuery, Chat, ErrorEvent, Message, Update, User

from autodetail_bots.bot.telegram.errors import ERROR_TEXT, on_error

USER = User(id=1, is_bot=False, first_name="Тест")
CHAT = Chat(id=1, type="private")


def make_message() -> Message:
    return Message(message_id=1, date=datetime.now(), chat=CHAT, from_user=USER, text="привет")


def test_error_on_message_answers_user_and_logs(monkeypatch, caplog):
    sent: list[Any] = []

    async def fake_answer(self, text, **kwargs):
        sent.append(text)

    monkeypatch.setattr(Message, "answer", fake_answer)
    event = ErrorEvent(update=Update(update_id=1, message=make_message()), exception=ValueError("boom"))

    with caplog.at_level(logging.ERROR):
        handled = asyncio.run(on_error(event))

    assert handled is True
    assert sent == [ERROR_TEXT]
    assert any(record.exc_info and record.exc_info[1] is event.exception for record in caplog.records)


def test_error_on_callback_shows_alert(monkeypatch):
    calls: list[tuple[Any, Any]] = []

    async def fake_answer(self, text=None, show_alert=None, **kwargs):
        calls.append((text, show_alert))

    monkeypatch.setattr(CallbackQuery, "answer", fake_answer)
    callback = CallbackQuery(id="1", from_user=USER, chat_instance="x", data="d", message=None)
    event = ErrorEvent(update=Update(update_id=1, callback_query=callback), exception=ValueError("boom"))

    assert asyncio.run(on_error(event)) is True
    assert calls == [(ERROR_TEXT, True)]


def test_error_while_notifying_user_does_not_crash(monkeypatch):
    async def failing_answer(self, text, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(Message, "answer", failing_answer)
    event = ErrorEvent(update=Update(update_id=1, message=make_message()), exception=ValueError("boom"))

    assert asyncio.run(on_error(event)) is True
