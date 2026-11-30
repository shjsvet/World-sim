"""Тесты пагинации летописи."""

from __future__ import annotations

from worldsim.ui.chronicle import PAGE_SIZE, page_count, paginate


def test_page_count() -> None:
    """Пустая летопись — одна страница, 61 событие — три."""
    assert page_count(0) == 1
    assert page_count(30) == 1
    assert page_count(31) == 2
    assert page_count(61) == 3


def test_paginate_first_page() -> None:
    """Первая страница содержит первые 30 элементов."""
    items = list(range(75))

    page = paginate(items, 1)

    assert page == list(range(30))
    assert PAGE_SIZE == 30


def test_paginate_last_page() -> None:
    """Последняя страница содержит остаток."""
    items = list(range(75))

    page = paginate(items, 3)

    assert page == list(range(60, 75))


def test_paginate_clamps_page() -> None:
    """Некорректная страница прижимается к диапазону."""
    items = list(range(10))

    assert paginate(items, 0) == items
    assert paginate(items, 99) == items
