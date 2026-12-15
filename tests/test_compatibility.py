from autodetail_bots.domain.compatibility import (
    Compatibility,
    Fitment,
    check_compatibility,
)

PRADO = 1
RAV4 = 2


def test_no_fitments_is_unknown():
    assert check_compatibility([], PRADO, 2015) == Compatibility.UNKNOWN


def test_matching_model_and_year_is_yes():
    fitments = [Fitment(PRADO, 2009, 2023)]
    assert check_compatibility(fitments, PRADO, 2015) == Compatibility.YES


def test_year_boundaries_are_inclusive():
    fitments = [Fitment(PRADO, 2009, 2023)]
    assert check_compatibility(fitments, PRADO, 2009) == Compatibility.YES
    assert check_compatibility(fitments, PRADO, 2023) == Compatibility.YES


def test_year_outside_range_is_no():
    fitments = [Fitment(PRADO, 2009, 2023)]
    assert check_compatibility(fitments, PRADO, 2008) == Compatibility.NO
    assert check_compatibility(fitments, PRADO, 2024) == Compatibility.NO


def test_other_model_is_no():
    fitments = [Fitment(PRADO, 2009, 2023)]
    assert check_compatibility(fitments, RAV4, 2015) == Compatibility.NO


def test_open_year_range():
    fitments = [Fitment(PRADO, 2015, None)]
    assert check_compatibility(fitments, PRADO, 2030) == Compatibility.YES
    assert check_compatibility(fitments, PRADO, 2014) == Compatibility.NO


def test_any_of_several_fitments_is_enough():
    fitments = [Fitment(RAV4, 2013, None), Fitment(PRADO, 2009, 2023)]
    assert check_compatibility(fitments, PRADO, 2010) == Compatibility.YES
