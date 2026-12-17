import pytest

from autodetail_bots.domain.pagination import PAGE_SIZE, clamp_page, page_count


@pytest.mark.parametrize(("total", "pages"), [(0, 1), (1, 1), (PAGE_SIZE, 1), (PAGE_SIZE + 1, 2), (25, 4)])
def test_page_count(total, pages):
    assert page_count(total) == pages


@pytest.mark.parametrize(("page", "expected"), [(-1, 1), (0, 1), (1, 1), (3, 3), (4, 3)])
def test_clamp_page(page, expected):
    assert clamp_page(page, 3) == expected
