from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.bot.telegram.card import render_card
from autodetail_bots.bot.telegram.common import STALE_TEXT, answer, edit, has_message
from autodetail_bots.bot.telegram.home import render_home
from autodetail_bots.bot.telegram.keyboards import (
    CAR_BACK_MAKES,
    CAR_BACK_MODELS,
    CAR_BACK_YEAR,
    CAR_CANCEL,
    CAR_CLEAR,
    CAR_PICK,
    CarCallback,
    CarClearCallback,
    EngineCallback,
    MakeCallback,
    ModelCallback,
    ProductCallback,
    back_button,
    engines_keyboard,
    options_keyboard,
    year_keyboard,
)
from autodetail_bots.domain.year import MIN_YEAR, max_year, parse_year
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository

router = Router()
router.callback_query.filter(has_message)

YEAR_PROMPT = "Напиши год выпуска автомобиля, например 2015."
LOST_TEXT = "Что-то потерялось. Напиши название или артикул, и я поищу заново."

CARD_GONE_TEXT = "Этого товара больше нет в каталоге."
SAVED_TEXT = "Автомобиль сохранён ✅"
CLEARED_TEXT = "Автомобиль убран. Бот работает без привязки к нему."
STEPS = 4


def _step(number: int, text: str) -> str:
    """Подпись шага подбора автомобиля над вопросом."""
    return f"🚗 Подбор автомобиля · шаг {number} из {STEPS}\n{text}"


class VehicleForm(StatesGroup):
    year = State()


async def _card_origin(state: FSMContext) -> ProductCallback | None:
    """Карточка, из которой начали выбор. None, если начали с главного экрана."""
    saved = (await state.get_data()).get("vehicle_card")
    return ProductCallback(**saved) if saved else None


async def _show_makes(message: Message, session: AsyncSession, state: FSMContext) -> None:
    makes = await CatalogRepository(session).list_makes()
    back_text = "← К товару" if await _card_origin(state) else "← В начало"
    await edit(
        message,
        _step(1, "Выбери марку:"),
        options_keyboard(makes, lambda i: MakeCallback(id=i), back_text, CAR_CANCEL),
    )


async def _show_models(message: Message, session: AsyncSession, state: FSMContext, make_id: int) -> None:
    models = await CatalogRepository(session).list_models(make_id)
    if not models:
        await _show_makes(message, session, state)
        return
    await edit(
        message,
        _step(2, "Выбери модель:"),
        options_keyboard(models, lambda i: ModelCallback(id=i), "← К маркам", CAR_BACK_MAKES, cancel=True),
    )


async def _ask_year(message: Message, state: FSMContext) -> None:
    await state.set_state(VehicleForm.year)
    label = (await state.get_data()).get("car_label")
    title = f"<b>{escape(label)}</b>\n" if label else ""
    await edit(message, _step(3, f"{title}{YEAR_PROMPT}"), year_keyboard())


async def _finish(message: Message, session: AsyncSession, state: FSMContext, user_id: int) -> None:
    """Вернуть пользователя туда, откуда он пришёл: к карточке товара или на главный экран."""
    origin = await _card_origin(state)
    await state.set_state(None)
    await state.update_data(vehicle_card=None, make_id=None, model_id=None, year=None, car_label=None)
    if origin is None:
        await edit(message, *await render_home(session, user_id))
        return
    await _show_card(message, session, user_id, origin)


async def _show_card(message: Message, session: AsyncSession, user_id: int, origin: ProductCallback) -> None:
    rendered = await render_card(session, user_id, origin)
    if rendered is None:
        back_text, back_data = back_button(origin)
        await edit(message, CARD_GONE_TEXT, options_keyboard([], lambda i: MakeCallback(id=i), back_text, back_data))
        return
    await edit(message, *rendered)


@router.callback_query(CarCallback.filter())
async def start_from_card(
    callback: CallbackQuery,
    callback_data: CarCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await answer(callback)
    await state.set_state(None)
    await state.update_data(vehicle_card=callback_data.model_dump())
    if isinstance(callback.message, Message):
        await _show_makes(callback.message, session, state)


@router.callback_query(F.data == CAR_PICK)
async def start_from_home(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await answer(callback)
    await state.set_state(None)
    await state.update_data(vehicle_card=None)
    if isinstance(callback.message, Message):
        await _show_makes(callback.message, session, state)


@router.callback_query(F.data == CAR_CLEAR)
async def clear_from_home(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await answer(callback, CLEARED_TEXT)
    await state.set_state(None)
    await UserRepository(session).clear_vehicle(callback.from_user.id)
    if isinstance(callback.message, Message):
        await edit(callback.message, *await render_home(session, callback.from_user.id))


@router.callback_query(CarClearCallback.filter())
async def clear_from_card(
    callback: CallbackQuery,
    callback_data: CarClearCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await answer(callback, CLEARED_TEXT)
    await state.set_state(None)
    await state.update_data(vehicle_card=None)
    await UserRepository(session).clear_vehicle(callback.from_user.id)
    if isinstance(callback.message, Message):
        origin = ProductCallback(**callback_data.model_dump())
        await _show_card(callback.message, session, callback.from_user.id, origin)


@router.callback_query(F.data == CAR_BACK_MAKES)
async def back_to_makes(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await answer(callback)
    await state.set_state(None)
    if isinstance(callback.message, Message):
        await _show_makes(callback.message, session, state)


@router.callback_query(F.data == CAR_CANCEL)
async def cancel_choosing(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await answer(callback)
    if isinstance(callback.message, Message):
        await _finish(callback.message, session, state, callback.from_user.id)


@router.callback_query(MakeCallback.filter())
async def make_chosen(
    callback: CallbackQuery,
    callback_data: MakeCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await answer(callback)
    await state.set_state(None)
    await state.update_data(make_id=callback_data.id)
    if isinstance(callback.message, Message):
        await _show_models(callback.message, session, state, callback_data.id)


@router.callback_query(F.data == CAR_BACK_MODELS)
async def back_to_models(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await answer(callback)
    await state.set_state(None)
    if not isinstance(callback.message, Message):
        return
    make_id = (await state.get_data()).get("make_id")
    if make_id:
        await _show_models(callback.message, session, state, make_id)
    else:
        await _show_makes(callback.message, session, state)


@router.callback_query(ModelCallback.filter())
async def model_chosen(
    callback: CallbackQuery,
    callback_data: ModelCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    label = await CatalogRepository(session).get_model_label(callback_data.id)
    if label is None:
        await answer(callback, STALE_TEXT, alert=True)
        return
    await answer(callback)
    await state.update_data(model_id=callback_data.id, car_label=label)
    if isinstance(callback.message, Message):
        await _ask_year(callback.message, state)


@router.callback_query(F.data == CAR_BACK_YEAR)
async def back_to_year(callback: CallbackQuery, state: FSMContext) -> None:
    if (await state.get_data()).get("model_id") is None:
        await answer(callback, STALE_TEXT, alert=True)
        return
    await answer(callback)
    if isinstance(callback.message, Message):
        await _ask_year(callback.message, state)


@router.message(VehicleForm.year, F.text, ~F.text.startswith("/"))
async def year_entered(message: Message, session: AsyncSession, state: FSMContext) -> None:
    year = parse_year(message.text or "")
    if year is None:
        await message.answer(
            f"Нужен год из четырёх цифр, от {MIN_YEAR} до {max_year()}. Попробуй ещё раз.",
            reply_markup=year_keyboard(),
        )
        return

    await state.set_state(None)
    model_id = (await state.get_data()).get("model_id")
    if model_id is None:
        await message.answer(LOST_TEXT)
        return

    await state.update_data(year=year)
    engines = await CatalogRepository(session).list_engines(model_id)
    label = (await state.get_data()).get("car_label")
    title = f"<b>{escape(label)}, {year}</b>\n" if label else ""
    await message.answer(_step(4, f"{title}Выбери двигатель:"), reply_markup=engines_keyboard(engines))


@router.callback_query(EngineCallback.filter())
async def engine_chosen(
    callback: CallbackQuery,
    callback_data: EngineCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    model_id, year = data.get("model_id"), data.get("year")
    if model_id is None or year is None:
        await answer(callback, STALE_TEXT, alert=True)
        return
    engine_id = callback_data.id or None
    # кнопка из старого сообщения может нести двигатель другой модели
    if engine_id is not None:
        engines = await CatalogRepository(session).list_engines(model_id)
        if engine_id not in {engine.id for engine in engines}:
            await answer(callback, STALE_TEXT, alert=True)
            return

    await answer(callback, SAVED_TEXT)
    if not isinstance(callback.message, Message):
        return
    await UserRepository(session).save_vehicle(callback.from_user.id, model_id, year, engine_id)
    await _finish(callback.message, session, state, callback.from_user.id)
