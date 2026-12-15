from autodetail_bots.bot.home_text import START_TEXT, format_home


def test_home_without_vehicle_is_plain_greeting():
    assert format_home(None) == START_TEXT


def test_home_shows_vehicle():
    text = format_home("Toyota Camry, 2018")
    assert text.startswith(START_TEXT)
    assert text.endswith("🚗 Автомобиль: Toyota Camry, 2018")


def test_home_escapes_html_in_vehicle():
    assert "&lt;b&gt;" in format_home("<b>Модель</b>")
