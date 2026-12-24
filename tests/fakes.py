"""Подмены для проверки хендлеров без Telegram и PostgreSQL."""

import asyncio
import itertools
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, InaccessibleMessage, InlineKeyboardMarkup, Message, Update, User

from autodetail_bots.bot.telegram import card, catalog, home, search, vehicle
from autodetail_bots.domain.compatibility import Fitment
from autodetail_bots.domain.entities import Category, Option, Product, SavedVehicle, StoreContact, StoreStock
from autodetail_bots.main import build_dispatcher

USER = User(id=100, is_bot=False, first_name="Тест")
CHAT = Chat(id=100, type="private")


class Data:
    def __init__(self) -> None:
        self.products: dict[int, Product] = {}
        self.fitments: dict[int, list[Fitment]] = {}
        self.categories = {1: Category(1, "Фильтры", None)}
        self.vehicle: SavedVehicle | None = None

    def add_products(self, count: int, category_id: int = 1) -> None:
        start = len(self.products) + 1
        for i in range(start, start + count):
            self.products[i] = Product(i, f"OF-{i}", f"Фильтр {i:03}", "Toyota", Decimal(100), category_id)


class FakeCatalog:
    def __init__(self, data: Data) -> None:
        self.data = data

    def _found(self, query: str) -> list[Product]:
        return [p for p in self.data.products.values() if query.lower() in p.name.lower()]

    def _in_category(self, category_id: int) -> list[Product]:
        return [p for p in self.data.products.values() if p.category_id == category_id]

    async def count_search(self, query: str) -> int:
        return len(self._found(query))

    async def search_products(self, query: str, limit: int, offset: int = 0) -> list[Product]:
        return self._found(query)[offset : offset + limit]

    async def count_products(self, category_id: int) -> int:
        return len(self._in_category(category_id))

    async def list_products(self, category_id: int, limit: int, offset: int = 0) -> list[Product]:
        return self._in_category(category_id)[offset : offset + limit]

    async def get_product(self, product_id: int) -> Product | None:
        return self.data.products.get(product_id)

    async def get_fitments(self, product_id: int) -> list[Fitment]:
        return self.data.fitments.get(product_id, [])

    async def get_fitments_for(self, product_ids: list[int]) -> dict[int, list[Fitment]]:
        return {i: self.data.fitments[i] for i in product_ids if i in self.data.fitments}

    async def list_store_contacts(self) -> list[StoreContact]:
        return [StoreContact("Центр", "ул. Тестовая, 1", "Якутск", "+7 (4112) 00-00-01")]

    async def get_stock(self, product_id: int) -> list[StoreStock]:
        return []

    async def get_category(self, category_id: int) -> Category | None:
        return self.data.categories.get(category_id)

    async def list_categories(self, parent_id: int | None = None) -> list[Option]:
        return [Option(c.id, c.name) for c in self.data.categories.values() if c.parent_id == parent_id]

    async def list_makes(self) -> list[Option]:
        return [Option(1, "Toyota")]

    async def list_models(self, make_id: int) -> list[Option]:
        return [Option(5, "Camry")] if make_id == 1 else []

    async def get_model_label(self, model_id: int) -> str | None:
        return "Toyota Camry" if model_id == 5 else None

    async def list_engines(self, model_id: int) -> list[Option]:
        return [Option(7, "2.5")]


class FakeUsers:
    def __init__(self, data: Data) -> None:
        self.data = data

    async def get_vehicle(self, telegram_id: int) -> SavedVehicle | None:
        return self.data.vehicle

    async def save_vehicle(self, telegram_id: int, model_id: int, year: int, engine_id: int | None) -> None:
        self.data.vehicle = SavedVehicle(model_id, year, engine_id, f"Toyota Camry, {year}")

    async def clear_vehicle(self, telegram_id: int) -> None:
        self.data.vehicle = None


class FakeDbSession:
    async def __aenter__(self) -> FakeDbSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass

    async def commit(self) -> None:
        pass


class FakeTelegram(BaseSession):
    """Запоминает всё, что бот отправил бы в Telegram."""

    def __init__(self) -> None:
        super().__init__()
        self.requests: list[TelegramMethod[Any]] = []
        self.edit_error: str | None = None

    async def make_request(self, bot: Bot, method: TelegramMethod[Any], timeout: int | None = None) -> Any:
        self.requests.append(method)
        if isinstance(method, EditMessageText) and self.edit_error:
            raise TelegramBadRequest(method=method, message=self.edit_error)
        return True

    async def stream_content(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError

    async def close(self) -> None:
        pass


dispatcher = build_dispatcher(FakeDbSession)  # type: ignore[arg-type]  # один на процесс: роутеры модульные


class Chatting:
    """Пользователь, который пишет боту и нажимает кнопки."""

    def __init__(self, monkeypatch: Any, data: Data) -> None:
        for module in (card, catalog, home, search, vehicle):
            if hasattr(module, "CatalogRepository"):
                monkeypatch.setattr(module, "CatalogRepository", lambda session: FakeCatalog(data))
            if hasattr(module, "UserRepository"):
                monkeypatch.setattr(module, "UserRepository", lambda session: FakeUsers(data))
        dispatcher.storage.storage.clear()  # type: ignore[attr-defined]
        self.telegram = FakeTelegram()
        self.bot = Bot("1:test", session=self.telegram)
        self.ids = itertools.count(1)
        self.markup: InlineKeyboardMarkup | None = None
        self.text = ""
        self.alert: str | None = None

    def _feed(self, **update: Any) -> None:
        before = len(self.telegram.requests)
        self.alert = None
        asyncio.run(dispatcher.feed_update(self.bot, Update(update_id=next(self.ids), **update)))
        for request in self.telegram.requests[before:]:
            if isinstance(request, SendMessage | EditMessageText):
                self.text = request.text
                self.markup = request.reply_markup  # type: ignore[assignment]
            elif isinstance(request, AnswerCallbackQuery):
                self.alert = request.text

    def send(self, text: str) -> None:
        message = Message(message_id=next(self.ids), date=datetime.now(UTC), chat=CHAT, from_user=USER, text=text)
        self._feed(message=message)

    def press_data(self, data: str, accessible: bool = True) -> None:
        message: Message | InaccessibleMessage
        if accessible:
            message = Message(message_id=1, date=datetime.now(UTC), chat=CHAT, text="x")
        else:
            message = InaccessibleMessage(chat=CHAT, message_id=1, date=0)
        query = CallbackQuery(id="1", from_user=USER, chat_instance="1", message=message, data=data)
        self._feed(callback_query=query)

    def buttons(self) -> dict[str, str]:
        assert self.markup is not None
        return {b.text: b.callback_data or "" for row in self.markup.inline_keyboard for b in row}

    def data_of(self, part: str) -> str:
        return next(data for text, data in self.buttons().items() if part in text)

    def press(self, part: str) -> None:
        self.press_data(self.data_of(part))

    def product_buttons(self) -> list[str]:
        return [text for text, data in self.buttons().items() if data.startswith("p:")]
