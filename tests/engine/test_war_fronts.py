"""Тесты дополнительных фронтов войны."""

from __future__ import annotations

from worldsim.core.diplomacy import War
from worldsim.core.faction import Faction, Ideology
from worldsim.core.geography import Biome, RegionData, WorldMap
from worldsim.core.rng import Rng
from worldsim.core.state import WorldConfig, WorldState
from worldsim.engine.rules import BattleRequest, StepContext
from worldsim.engine.rules.war_fronts import WarFrontRule


def make_state(*, war: War | None = None) -> WorldState:
    """Создаёт мир с пограничными тайлами."""
    owners = {0: 0, 1: 1, 4: 1}
    tiles = tuple(
        RegionData(
            id=index,
            x=index % 4,
            y=index // 4,
            biome=Biome.PLAINS,
            fertility=50.0,
            elevation=100.0,
            population=100,
            population_capacity=1_000,
            owner_id=owners.get(index),
        )
        for index in range(16)
    )
    factions = tuple(
        Faction(
            id=index,
            name=f"Фракция {index}",
            color="#112233" if index == 0 else "#445566",
            ideology=Ideology.MILITARIST,
            culture="Люди",
            capital_tile_id=index,
        )
        for index in range(2)
    )
    return WorldState(
        config=WorldConfig(seed=1, size=4, initial_factions=2),
        year=10,
        map=WorldMap(size=4, tiles=tiles),
        factions=factions,
        wars=(war,) if war is not None else (),
    )


def test_fronts_add_border_battles() -> None:
    """Активная война получает несколько пограничных заявок."""
    state = make_state(war=War(id=0, attacker_id=0, defender_id=1, started_year=5, active=True))
    context = StepContext(year=10, config=state.config, rng=Rng(1))

    WarFrontRule().apply(state, context)

    assert context.pending_battles
    assert all(battle.attacker_id == 0 for battle in context.pending_battles)
    assert all(battle.defender_id == 1 for battle in context.pending_battles)


def test_fronts_do_not_duplicate_pending_battles() -> None:
    """Уже стоящая в очереди заявка не дублируется."""
    state = make_state(war=War(id=0, attacker_id=0, defender_id=1, started_year=5, active=True))
    context = StepContext(
        year=10,
        config=state.config,
        rng=Rng(1),
        pending_battles=[BattleRequest(attacker_id=0, defender_id=1, tile_id=1)],
    )

    WarFrontRule().apply(state, context)

    keys = [
        (battle.attacker_id, battle.defender_id, battle.tile_id)
        for battle in context.pending_battles
    ]
    assert len(keys) == len(set(keys))


def test_fronts_skip_truce() -> None:
    """Во время перемирия новых заявок нет."""
    state = make_state(
        war=War(
            id=0,
            attacker_id=0,
            defender_id=1,
            started_year=0,
            active=False,
            truce_until_year=20,
        )
    )
    context = StepContext(year=10, config=state.config, rng=Rng(1))

    WarFrontRule().apply(state, context)

    assert context.pending_battles == []


def test_no_war_no_battles() -> None:
    """Без войны правило ничего не делает."""
    state = make_state()
    context = StepContext(year=10, config=state.config, rng=Rng(1))

    WarFrontRule().apply(state, context)

    assert context.pending_battles == []
