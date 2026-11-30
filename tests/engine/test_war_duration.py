"""Тесты длительности войн."""

from __future__ import annotations

from worldsim.core.diplomacy import War
from worldsim.core.events import EventType
from worldsim.core.faction import Faction, Ideology
from worldsim.core.geography import Biome, RegionData, WorldMap
from worldsim.core.rng import Rng
from worldsim.core.state import WorldConfig, WorldState
from worldsim.engine.rules import StepContext
from worldsim.engine.rules.war_duration import WarDurationRule


def make_faction(faction_id: int) -> Faction:
    """Создаёт фракцию для войны."""
    return Faction(
        id=faction_id,
        name=f"Фракция {faction_id}",
        color="#112233" if faction_id == 0 else "#445566",
        ideology=Ideology.MILITARIST,
        culture="Люди",
        capital_tile_id=faction_id,
    )


def make_state(war: War) -> WorldState:
    """Создаёт мир с двумя фракциями и войной."""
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
            owner_id=0 if index == 0 else 1 if index == 1 else None,
        )
        for index in range(16)
    )
    return WorldState(
        config=WorldConfig(seed=1, size=4, initial_factions=2),
        year=0,
        map=WorldMap(size=4, tiles=tiles),
        factions=(make_faction(0), make_faction(1)),
        wars=(war,),
    )


def run_rule(state: WorldState, year: int) -> object:
    """Выполняет правило длительности."""
    context = StepContext(year=year, config=state.config, rng=Rng(1))
    return WarDurationRule().apply(state, context)


def test_war_closes_after_target_years() -> None:
    """Война с id 0 закрывается на третьем году."""
    war = War(id=0, attacker_id=0, defender_id=1, started_year=0, active=True)
    state = make_state(war)

    assert run_rule(state, 2).wars is None  # type: ignore[attr-defined]

    outcome = run_rule(state, 3)
    assert outcome.wars is not None  # type: ignore[attr-defined]
    assert outcome.wars[0].active is False  # type: ignore[attr-defined]
    assert outcome.wars[0].truce_until_year == 13  # type: ignore[attr-defined]
    assert any(
        event.type is EventType.PEACE_TREATY
        for event in outcome.events  # type: ignore[attr-defined]
    )


def test_war_with_id_one_closes_after_four_years() -> None:
    """Война с id 1 закрывается на четвёртом году."""
    war = War(id=1, attacker_id=0, defender_id=1, started_year=0, active=True)
    state = make_state(war)

    assert run_rule(state, 3).wars is None  # type: ignore[attr-defined]

    outcome = run_rule(state, 4)
    assert outcome.wars is not None  # type: ignore[attr-defined]
    assert outcome.wars[0].active is False  # type: ignore[attr-defined]


def test_inactive_war_is_not_closed_twice() -> None:
    """Неактивная война не получает новый мир."""
    war = War(
        id=0,
        attacker_id=0,
        defender_id=1,
        started_year=0,
        active=False,
        truce_until_year=15,
    )
    state = make_state(war)

    outcome = run_rule(state, 30)

    assert outcome.wars is None  # type: ignore[attr-defined]
    assert outcome.events == ()  # type: ignore[attr-defined]
