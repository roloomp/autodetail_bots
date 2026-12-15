from datetime import date

MIN_YEAR = 1970


def max_year(today: date | None = None) -> int:
    """Самый поздний допустимый год выпуска: следующий год (модельный год часто опережает календарный)."""
    return (today or date.today()).year + 1


def parse_year(text: str, today: date | None = None) -> int | None:
    """Разбирает год выпуска из текста пользователя. Если это не подходящий год, возвращает None.

    Принимает ровно четыре обычные арабские цифры. Символы, которые только похожи на цифры
    (², ①, ２０２０), и пробелы внутри числа не проходят: int() на них падает или даёт неожиданный год.
    """
    text = text.strip()
    if len(text) != 4 or not text.isascii() or not text.isdecimal():
        return None
    year = int(text)
    if MIN_YEAR <= year <= max_year(today):
        return year
    return None
