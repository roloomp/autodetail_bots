from html import escape

START_TEXT = (
    "Привет! Я бот магазина «Автодеталь».\n\n"
    "Напиши название запчасти или артикул, например «масляный фильтр» или OF-1001, "
    "и я покажу цену и наличие по магазинам. Или открой каталог и выбери запчасть по категориям."
)


def format_home(vehicle_label: str | None) -> str:
    """Текст стартового экрана. Если автомобиль уже выбран, показываем его."""
    if not vehicle_label:
        return START_TEXT
    return f"{START_TEXT}\n\n🚗 Автомобиль: {escape(vehicle_label)}"
