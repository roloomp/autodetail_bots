from datetime import date

import pytest

from autodetail_bots.domain.year import MIN_YEAR, max_year, parse_year

TODAY = date(2026, 12, 14)


def test_normal_year():
    assert parse_year("2015", TODAY) == 2015


def test_spaces_around_are_ignored():
    assert parse_year("  2015 \n", TODAY) == 2015


def test_boundaries():
    assert parse_year(str(MIN_YEAR), TODAY) == MIN_YEAR
    assert parse_year("2027", TODAY) == 2027  # следующий год допустим
    assert max_year(TODAY) == 2027


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "abc",
        "20 20",
        "201",
        "20155",
        "-2015",
        "2015.0",
        "1969",
        "2028",
        "2999",
        "²",  # isdigit() даёт True, int() падает
        "²⁰¹⁵",
        "①②③④",
        "２０１５",  # полноширинные цифры
        "٢٠١٥",  # арабо-индийские цифры
    ],
)
def test_bad_input_is_rejected(text):
    assert parse_year(text, TODAY) is None
