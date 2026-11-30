"""200-летний интеграционный тест баланса мира."""

from __future__ import annotations

import pytest

from worldsim.core.chronicle import Chronicle
from worldsim.core.state import WorldConfig
from worldsim.engine.engine import SimulationEngine
from worldsim.engine.presets import default_rules
from worldsim.generator.world import create_world

pytestmark = pytest.mark.integration


def test_200_year_balance() -> None:
    """За 200 лет нет голода, роста в минус и войн длиннее 7 лет."""
    initial = create_world(WorldConfig(seed=42, size=64, initial_factions=4))
    initial_population = {
        faction.id: sum(
            tile.population for tile in initial.map.tiles if tile.owner_id == faction.id
        )
        for faction in initial.factions
    }
    engine = SimulationEngine(default_rules(), Chronicle(), initial_state=initial)
    territory_changes = 0
    for _ in range(200):
        before = tuple(tile.owner_id for tile in engine.state.map.tiles)
        engine.step()
        after = tuple(tile.owner_id for tile in engine.state.map.tiles)
        territory_changes += sum(
            1 for left, right in zip(before, after, strict=True) if left != right
        )

    state = engine.state
    assert state.year == 200
    assert territory_changes > 100

    for faction in state.factions:
        tiles = [tile for tile in state.map.tiles if tile.owner_id == faction.id]
        population = sum(tile.population for tile in tiles)
        production = sum(tile.food_output() for tile in tiles)
        mana_cap = 100 + 10 * len(tiles)
        assert production >= population * 0.5
        assert population > initial_population[faction.id]
        assert faction.treasury > 0
        assert faction.mana_pool <= mana_cap

    for war in state.wars:
        end = war.truce_until_year - 10 if war.truce_until_year is not None else 200
        duration = end - war.started_year
        if war.active:
            assert 0 <= duration <= 5
        else:
            assert 3 <= duration <= 5
