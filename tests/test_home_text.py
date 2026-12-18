from autodetail_bots.bot.home_text import NO_VEHICLE_TEXT, START_TEXT, format_home


def test_home_without_vehicle_says_it_is_optional():
    text = format_home(None)
    assert text.startswith(START_TEXT)
    assert text.endswith(NO_VEHICLE_TEXT)


def test_home_shows_vehicle():
    text = format_home("Toyota Camry, 2018")
    assert text.startswith(START_TEXT)
    assert "🚗 <b>Автомобиль:</b> Toyota Camry, 2018" in text
    assert NO_VEHICLE_TEXT not in text


def test_home_escapes_html_in_vehicle():
    assert "&lt;b&gt;" in format_home("<b>Модель</b>")
