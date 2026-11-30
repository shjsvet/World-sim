"""Пагинация летописи для интерфейса."""

from __future__ import annotations

from collections.abc import Sequence
from math import ceil
from typing import TypeVar

PAGE_SIZE = 30

T = TypeVar("T")


def page_count(total: int, page_size: int = PAGE_SIZE) -> int:
    """Количество страниц при заданном размере."""
    if total <= 0 or page_size <= 0:
        return 1
    return ceil(total / page_size)


def paginate(items: Sequence[T], page: int, page_size: int = PAGE_SIZE) -> list[T]:
    """Возвращает строки выбранной страницы (нумерация с единицы)."""
    pages = page_count(len(items), page_size)
    current = max(1, min(page, pages))
    start = (current - 1) * page_size
    return list(items[start : start + page_size])
