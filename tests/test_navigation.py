import pytest
from fakes import Chatting, Data

from autodetail_bots.bot.telegram.common import STALE_TEXT
from autodetail_bots.bot.telegram.search import NOT_FOUND_TEXT, RESULTS_EXPIRED_TEXT
from autodetail_bots.bot.telegram.vehicle import YEAR_PROMPT
from autodetail_bots.domain.compatibility import Fitment
from autodetail_bots.domain.entities import SavedVehicle

CAMRY = SavedVehicle(5, 2015, None, "Toyota Camry, 2015")


@pytest.fixture
def data() -> Data:
    data = Data()
    data.add_products(20)
    return data


@pytest.fixture
def chat(monkeypatch, data) -> Chatting:
    return Chatting(monkeypatch, data)


def open_category(chat: Chatting) -> None:
    chat.send("/start")
    chat.press("Каталог")
    chat.press("Фильтры")


def test_main_menu(chat):
    chat.send("/start")
    assert list(chat.buttons()) == ["🔍 Поиск", "📂 Каталог", "🚗 Подобрать по автомобилю", "❓ Помощь"]


def test_help_shows_store_phones_and_returns_home(chat):
    chat.send("/start")
    chat.press("Помощь")
    assert "+7 (4112) 00-00-01" in chat.text
    chat.press("В начало")
    assert "Привет" in chat.text


def test_search_pages_first_middle_last(chat):
    chat.send("фильтр")
    assert len(chat.product_buttons()) == 8
    assert "страница 1 из 3" in chat.text
    assert "‹ Назад" not in chat.buttons()

    chat.press("Далее")
    assert "Фильтр 009" in chat.product_buttons()[0]
    assert {"‹ Назад", "2/3", "Далее ›"} <= set(chat.buttons())

    chat.press("Далее")
    assert len(chat.product_buttons()) == 4
    assert "Далее ›" not in chat.buttons()


def test_page_out_of_range_is_clamped(chat):
    chat.send("фильтр")
    ref = chat.data_of("Далее").split(":")[1]
    chat.press_data(f"sp:{ref}:99")
    assert "страница 3 из 3" in chat.text
    assert chat.alert is not None


def test_old_results_keep_their_own_query(chat):
    chat.send("фильтр")
    old_next = chat.data_of("Далее")
    chat.send("фильтр 01")
    chat.press_data(old_next)
    assert "«фильтр»" in chat.text
    assert "страница 2 из 3" in chat.text


def test_back_from_card_returns_to_search_page(chat):
    chat.send("фильтр")
    chat.press("Далее")
    page = chat.buttons()
    chat.press("Фильтр 010")
    chat.press("К результатам")
    assert chat.buttons() == page


def test_back_from_card_returns_to_category_page(chat):
    open_category(chat)
    chat.press("Далее")
    page = chat.buttons()
    chat.press("Фильтр 010")
    chat.press("К категории")
    assert chat.buttons() == page


def test_old_card_keeps_its_own_context_after_choosing_vehicle(chat):
    chat.send("фильтр")
    chat.press("Фильтр 001")
    old_card_car = chat.data_of("Проверить совместимость")
    open_category(chat)
    chat.press("Далее")
    chat.press("Фильтр 010")

    chat.press_data(old_card_car)
    chat.press("Toyota")
    chat.press("Camry")
    chat.send("2015")
    chat.press("2.5")

    assert "Фильтр 001" in chat.text
    assert "К результатам" in " ".join(chat.buttons())


@pytest.mark.parametrize("step", [0, 1, 2, 3])
def test_cancel_returns_to_card_from_every_step(chat, step):
    open_category(chat)
    chat.press("Фильтр 001")
    chat.press("Проверить совместимость")
    actions = [lambda: chat.press("Toyota"), lambda: chat.press("Camry"), lambda: chat.send("2015")]
    for action in actions[:step]:
        action()
    chat.press("К товару" if step == 0 else "Отмена")
    assert "Фильтр 001" in chat.text
    assert "К категории" in " ".join(chat.buttons())


def test_statuses_hidden_without_vehicle(chat):
    chat.send("фильтр")
    assert "Совместим" not in chat.text
    assert not any(t.startswith(("✅", "❌", "❔")) for t in chat.product_buttons())


@pytest.mark.parametrize("from_catalog", [False, True])
def test_statuses_in_lists(chat, data, from_catalog):
    data.vehicle = CAMRY
    data.fitments = {1: [Fitment(5, 2010, None)], 2: [Fitment(6)]}
    if from_catalog:
        open_category(chat)
    else:
        chat.send("фильтр")
    assert [t[0] for t in chat.product_buttons()[:3]] == ["✅", "❌", "❔"]
    assert "❔ Неизвестно" in chat.text


def test_empty_search(chat):
    chat.send("нет такого")
    assert chat.text == NOT_FOUND_TEXT
    assert list(chat.buttons()) == ["📂 Каталог", "← В начало"]


def test_empty_category(chat, data):
    data.products.clear()
    open_category(chat)
    assert "пока нет товаров" in chat.text
    assert list(chat.buttons()) == ["← К каталогу"]


def test_results_expired_after_restart(chat):
    chat.press_data("sp:deadbeef:2")
    assert chat.text == RESULTS_EXPIRED_TEXT


def test_deleted_product(chat, data):
    chat.send("фильтр")
    del data.products[1]
    chat.press("Фильтр 001")
    assert chat.alert == "Товар не найден"


@pytest.mark.parametrize(
    "callback",
    ["garbage", "product:1", "back_to_results", "p:1:x:1:1", "cat:99999999999999999999", "model:404", "engine:7"],
)
def test_bad_or_stale_callback(chat, callback):
    chat.press_data(callback)
    assert chat.alert == STALE_TEXT


def test_inaccessible_message(chat):
    chat.press_data("catalog", accessible=False)
    assert chat.alert == STALE_TEXT


def test_engine_of_another_model_is_rejected(chat, data):
    chat.send("/start")
    chat.press("Подобрать")
    chat.press("Toyota")
    chat.press("Camry")
    chat.send("2015")
    chat.press_data("engine:999")
    assert chat.alert == STALE_TEXT
    assert data.vehicle is None


@pytest.mark.parametrize("leave", ["catalog", "back_to_start", "search_start"])
def test_leaving_year_step_restores_search(chat, leave):
    chat.send("/start")
    chat.press("Подобрать")
    chat.press("Toyota")
    chat.press("Camry")
    assert YEAR_PROMPT in chat.text
    chat.press_data(leave)
    chat.send("фильтр")
    assert "Нашлось" in chat.text


def test_start_command_during_year_step(chat):
    chat.send("/start")
    chat.press("Подобрать")
    chat.press("Toyota")
    chat.press("Camry")
    chat.send("/start")
    assert "Привет" in chat.text


def test_double_click_is_not_an_error(chat):
    chat.send("/start")
    chat.telegram.edit_error = "Bad Request: message is not modified"
    chat.press("Каталог")
    assert chat.alert is None


def test_each_product_is_its_own_button_with_price(chat):
    chat.send("фильтр 001")
    assert chat.product_buttons() == ["Фильтр 001 · Toyota · 100\u00a0₽"]


def test_next_button_appears_when_there_are_many_products(chat):
    chat.send("фильтр")
    assert len(chat.product_buttons()) == 8
    assert "Далее ›" in chat.buttons()
    chat.press("Далее")
    chat.press("Далее")
    assert "Далее ›" not in chat.buttons()
    assert "‹ Назад" in chat.buttons()


def test_list_shows_vehicle_for_statuses(chat, data):
    data.vehicle = CAMRY
    chat.send("фильтр")
    assert "🚗 Toyota Camry, 2015" in chat.text


def test_vehicle_steps_show_progress_and_model(chat):
    chat.send("/start")
    chat.press("Подобрать")
    assert "шаг 1 из 4" in chat.text
    chat.press("Toyota")
    assert "шаг 2 из 4" in chat.text
    chat.press("Camry")
    assert "шаг 3 из 4" in chat.text
    assert "Toyota Camry" in chat.text
    chat.send("2015")
    assert "шаг 4 из 4" in chat.text
    assert "Toyota Camry, 2015" in chat.text


def test_saving_vehicle_confirms(chat):
    chat.send("/start")
    chat.press("Подобрать")
    chat.press("Toyota")
    chat.press("Camry")
    chat.send("2015")
    chat.press("2.5")
    assert chat.alert == "Автомобиль сохранён ✅"
    assert "Toyota Camry, 2015" in chat.text


def test_clear_vehicle_from_home(chat, data):
    data.vehicle = CAMRY
    chat.send("/start")
    assert {"🚗 Сменить авто", "✖️ Убрать авто"} <= set(chat.buttons())
    chat.press("Убрать авто")
    assert data.vehicle is None
    assert "Автомобиль не выбран" in chat.text
    assert "🚗 Подобрать по автомобилю" in chat.buttons()
    assert "✖️ Убрать авто" not in chat.buttons()


def test_clear_vehicle_from_card_stays_on_card(chat, data):
    data.vehicle = CAMRY
    open_category(chat)
    chat.press("Фильтр 001")
    assert "🚗 Toyota Camry, 2015" in chat.text
    chat.press("Убрать авто")
    assert data.vehicle is None
    assert "Фильтр 001" in chat.text
    assert "Автомобиль не выбран" in chat.text
    assert "Совместимость: Неизвестно" in chat.text
    assert "К категории" in " ".join(chat.buttons())


def test_lists_have_no_statuses_after_clearing_vehicle(chat, data):
    data.vehicle = CAMRY
    chat.send("/start")
    chat.press("Убрать авто")
    chat.send("фильтр")
    assert "Совместим" not in chat.text
    assert "🚗" not in chat.text


def test_clear_vehicle_during_year_step_restores_search(chat, data):
    data.vehicle = CAMRY
    chat.send("/start")
    chat.press("Сменить авто")
    chat.press("Toyota")
    chat.press("Camry")
    chat.press_data("car_cancel")
    chat.press("Убрать авто")
    chat.send("фильтр")
    assert "Нашлось" in chat.text
