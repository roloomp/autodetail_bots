PAGE_SIZE = 8


def page_count(total: int, size: int = PAGE_SIZE) -> int:
    """Сколько страниц занимает список. У пустого списка одна пустая страница."""
    return max(1, -(-total // size))


def clamp_page(page: int, pages: int) -> int:
    """Ближайший существующий номер страницы (нумерация с 1)."""
    return min(max(page, 1), pages)
