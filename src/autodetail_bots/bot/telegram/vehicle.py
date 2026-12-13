from datetime import date

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from autodetail_bots.bot.telegram.card import render_card
from autodetail_bots.bot.telegram.keyboards import (
    CAR_BACK_MAKES,
    CAR_BACK_MODELS,
    CAR_BACK_YEAR,
    CAR_CANCEL,
    CAR_START,
    EngineCallback,
    MakeCallback,
    ModelCallback,
    engines_keyboard,
    options_keyboard,
    year_keyboard,
)
from autodetail_bots.infrastructure.db.repositories import CatalogRepository, UserRepository

router = Router()

YEAR_PROMPT = "Напиши год выпуска автомобиля, например 2015."
LOST_TEXT = "Что-то потерялось. Напиши название или артикул, и я поищу заново."
MIN_YEAR = 1970


class VehicleForm(StatesGroup):
    year = State()


async def _show_makes(message: Message, session: AsyncSession) -> None:
    makes = await CatalogRepository(session).list_makes()
    await message.edit_text(
        "Выбери марку автомобиля:",
        reply_markup=options_keyboard(makes, lambda i: MakeCallback(id=i), "← К товару", CAR_CANCEL),
    )


async def _show_models(message: Message, session: AsyncSession, make_id: int) -> None:
    models = await CatalogRepository(session).list_models(make_id)
    await message.edit_text(
        "Выбери модель:",
        reply_markup=options_keyboard(models, lambda i: ModelCallback(id=i), "← К маркам", CAR_BACK_MAKES),
    )


async def _ask_year(message: Message, state: FSMContext) -> None:
    await state.set_state(VehicleForm.year)
    await message.edit_text(YEAR_PROMPT, reply_markup=year_keyboard())


async def _show_card(message: Message, session: AsyncSession, state: FSMContext, user_id: int) -> None:
    product_id = (await state.get_data()).get("product_id")
    rendered = await render_card(session, state, user_id, product_id) if product_id else None
    if rendered is None:
        await message.edit_text(LOST_TEXT)
        return
    text, markup = rendered
    await message.edit_text(text, reply_markup=markup)


@router.callback_query(F.data.in_({CAR_START, CAR_BACK_MAKES}))
async def start_choosing(callback: CallbackQuery, session: AsyncSession) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await _show_makes(callback.message, session)


@router.callback_query(F.data == CAR_CANCEL)
async def cancel_choosing(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(None)
    if isinstance(callback.message, Message):
        await _show_card(callback.message, session, state, callback.from_user.id)


@router.callback_query(MakeCallback.filter())
async def make_chosen(
    callback: CallbackQuery,
    callback_data: MakeCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.update_data(make_id=callback_data.id)
    if isinstance(callback.message, Message):
        await _show_models(callback.message, session, callback_data.id)


@router.callback_query(F.data == CAR_BACK_MODELS)
async def back_to_models(callback: CallbackQuery, session: AsyncSession, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(None)
    if not isinstance(callback.message, Message):
        return
    make_id = (await state.get_data()).get("make_id")
    if make_id:
        await _show_models(callback.message, session, make_id)
    else:
        await _show_makes(callback.message, session)


@router.callback_query(ModelCallback.filter())
async def model_chosen(callback: CallbackQuery, callback_data: ModelCallback, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(model_id=callback_data.id)
    if isinstance(callback.message, Message):
        await _ask_year(callback.message, state)


@router.callback_query(F.data == CAR_BACK_YEAR)
async def back_to_year(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if isinstance(callback.message, Message):
        await _ask_year(callback.message, state)


@router.message(VehicleForm.year, F.text)
async def year_entered(message: Message, session: AsyncSession, state: FSMContext) -> None:
    text = (message.text or "").strip()
    max_year = date.today().year + 1
    if not text.isdigit() or not MIN_YEAR <= int(text) <= max_year:
        await message.answer(f"Нужен год числом от {MIN_YEAR} до {max_year}. Попробуй ещё раз.")
        return

    await state.set_state(None)
    model_id = (await state.get_data()).get("model_id")
    if model_id is None:
        await message.answer(LOST_TEXT)
        return

    await state.update_data(year=int(text))
    engines = await CatalogRepository(session).list_engines(model_id)
    await message.answer("Выбери двигатель:", reply_markup=engines_keyboard(engines))


@router.callback_query(EngineCallback.filter())
async def engine_chosen(
    callback: CallbackQuery,
    callback_data: EngineCallback,
    session: AsyncSession,
    state: FSMContext,
) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    model_id, year = data.get("model_id"), data.get("year")
    if model_id is None or year is None:
        await callback.message.edit_text(LOST_TEXT)
        return

    await UserRepository(session).save_vehicle(
        callback.from_user.id, model_id, year, callback_data.id or None
    )
    await _show_card(callback.message, session, state, callback.from_user.id)