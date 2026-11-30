"""Тесты пагинации летописи."""

from __future__ import annotations

from worldsim.ui.chronicle import PAGE_SIZE, page_count, paginate


def test_page_count() -> None:
    """Пустая летопись — одна страница, 31 событие — три."""
    assert page_count(0) == 1
    assert page_count(15) == 1
    assert page_count(16) == 2
    assert page_count(31) == 3


def test_paginate_first_page() -> None:
    """Первая страница содержит первые 15 элементов."""
    items = list(range(75))

    page = paginate(items, 1)

    assert page == list(range(15))
    assert PAGE_SIZE == 15


def test_paginate_last_page() -> None:
    """Последняя страница содержит остаток."""
    items = list(range(40))

    page = paginate(items, 3)

    assert page == list(range(30, 40))


def test_paginate_clamps_page() -> None:
    """Некорректная страница прижимается к диапазону."""
    items = list(range(10))

    assert paginate(items, 0) == items
    assert paginate(items, 99) == items
