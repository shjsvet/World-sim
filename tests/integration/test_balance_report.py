"""Тесты отчёта баланса."""

from __future__ import annotations

from scripts.balance_report import build_report


def test_report_contains_factions_and_wars() -> None:
    """Отчёт содержит фракции и раздел войн."""
    report = build_report(seed=1, size=16, years=5, factions=2)

    assert "# Баланс мира" in report
    assert "## Фракции" in report
    assert "## Войны" in report
    assert "Смен владельца" in report


def test_report_is_deterministic() -> None:
    """Одинаковые параметры дают одинаковый отчёт."""
    first = build_report(seed=7, size=16, years=3, factions=2)
    second = build_report(seed=7, size=16, years=3, factions=2)

    assert first == second
