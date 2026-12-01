"""Тесты сводки текущих войн."""

from __future__ import annotations

from worldsim.core.diplomacy import War
from worldsim.core.state import WorldConfig
from worldsim.generator.world import create_world
from worldsim.ui.wars import war_rows


def test_war_rows_show_sides_power_and_territory() -> None:
    """Строка войны содержит стороны, силы, длительность и захваты."""
    state = create_world(WorldConfig(seed=3, size=8, initial_factions=2))
    first, second = state.factions
    state = state.evolve(
        year=10,
        factions=(
            first.evolve(army_size=100.0, tech_level=5.0),
            second.evolve(army_size=50.0, tech_level=2.0),
        ),
        wars=(
            War(
                id=7,
                attacker_id=first.id,
                defender_id=second.id,
                started_year=4,
                battles=8,
                attacker_tiles_captured=2,
                defender_tiles_captured=1,
            ),
        ),
    )

    rows = war_rows(state)

    assert len(rows) == 1
    row = rows[0]
    assert row["Атакует"] == first.name
    assert row["Защищается"] == second.name
    assert row["Лет"] == 6
    assert row["Захвачено атакующим"] == 2
    assert row["Захвачено защитником"] == 1
    assert row["Битв"] == 8
    assert row["Перевес"].startswith("×")


def test_war_rows_skip_finished_wars() -> None:
    """Завершённые войны не попадают в блок текущих."""
    state = create_world(WorldConfig(seed=3, size=8, initial_factions=2))
    first, second = state.factions
    state = state.evolve(
        wars=(
            War(
                id=0,
                attacker_id=first.id,
                defender_id=second.id,
                started_year=0,
                active=False,
                truce_until_year=10,
            ),
        )
    )

    assert war_rows(state) == []
