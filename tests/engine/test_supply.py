"""Тесты внутреннего перераспределения ресурсов."""

from __future__ import annotations

from worldsim.core.faction import Faction, Ideology
from worldsim.core.geography import Biome, RegionData, ResourceType, WorldMap
from worldsim.core.rng import Rng
from worldsim.core.state import WorldConfig, WorldState
from worldsim.engine.rules import StepContext
from worldsim.engine.rules.supply import InternalSupplyRule, plan_supplies


def make_state(
    *,
    year: int = 5,
    target_owner: int = 0,
    source_amount: float = 20.0,
    target_amount: float = 1.0,
    target_unrest: float = 60.0,
    target_resource: ResourceType = ResourceType.FOOD,
) -> WorldState:
    """Создаёт два соседних тайла одной фракции с ресурсом."""
    tiles: list[RegionData] = []
    for index in range(16):
        data: dict[str, object] = {
            "id": index,
            "x": index % 4,
            "y": index // 4,
            "biome": Biome.PLAINS,
            "fertility": 50.0,
            "elevation": 100.0,
            "population": 100,
            "population_capacity": 1_000,
        }
        if index == 0:
            data.update(
                owner_id=0,
                resource_type=ResourceType.FOOD,
                resource_amount=source_amount,
                resource_depletion=100.0,
            )
        elif index == 1:
            data.update(
                owner_id=target_owner,
                resource_type=target_resource,
                resource_amount=target_amount,
                resource_depletion=100.0,
                unrest=target_unrest,
            )
        elif index == 5:
            data["owner_id"] = 1
        tiles.append(RegionData.model_validate(data))
    return WorldState(
        config=WorldConfig(seed=1, size=4, initial_factions=2),
        year=year,
        map=WorldMap(size=4, tiles=tuple(tiles)),
        factions=(
            Faction(
                id=0,
                name="Фракция 0",
                color="#112233",
                ideology=Ideology.MILITARIST,
                culture="Люди",
                capital_tile_id=0,
            ),
            Faction(
                id=1,
                name="Фракция 1",
                color="#445566",
                ideology=Ideology.MILITARIST,
                culture="Люди",
                capital_tile_id=5,
            ),
        ),
    )


def run(state: WorldState) -> object:
    """Выполняет правило поставок."""
    context = StepContext(year=state.year, config=state.config, rng=Rng(1))
    return InternalSupplyRule().apply(state, context)


def test_supply_transfers_resource_to_needy_tile() -> None:
    """Ресурс идёт от богатого соседа к бедному."""
    state = make_state()

    outcome = run(state)

    updates = {update.tile_id: update for update in outcome.tile_updates}  # type: ignore[attr-defined]
    assert updates[1].resource_amount == 5.0
    assert updates[0].resource_amount == 16.0
    assert updates[1].unrest == 55.0
    assert updates[1].happiness == 52.0
    assert outcome.events == ()  # type: ignore[attr-defined]


def test_plan_contains_supply_without_events() -> None:
    """План содержит поставку и не пишет событий."""
    state = make_state()

    transfers = plan_supplies(state)

    assert len(transfers) == 1
    assert transfers[0].source_id == 0
    assert transfers[0].target_id == 1
    assert transfers[0].amount == 4.0


def test_supply_can_assign_resource_to_empty_tile() -> None:
    """Тайл без ресурса получает тип и запас от соседа."""
    state = make_state(
        target_resource=ResourceType.NONE,
        target_amount=0.0,
    )

    outcome = run(state)

    updates = {update.tile_id: update for update in outcome.tile_updates}  # type: ignore[attr-defined]
    assert updates[1].resource_type is ResourceType.FOOD
    assert updates[1].resource_amount == 4.0


def test_supply_only_runs_every_five_years() -> None:
    """В промежуточные годы поставок нет."""
    state = make_state(year=4)

    outcome = run(state)

    assert outcome.tile_updates == ()  # type: ignore[attr-defined]
    assert outcome.events == ()  # type: ignore[attr-defined]


def test_supply_does_not_cross_faction_border() -> None:
    """Нельзя перераспределять ресурс чужой фракции."""
    state = make_state(target_owner=1)

    outcome = run(state)

    updates = {update.tile_id: update for update in outcome.tile_updates}  # type: ignore[attr-defined]
    assert 0 not in updates
    assert updates[1].resource_amount <= 1.0


def test_supply_needs_a_richer_neighbour() -> None:
    """Без более богатого соседа передачи нет."""
    state = make_state(source_amount=1.0)

    outcome = run(state)

    assert outcome.tile_updates == ()  # type: ignore[attr-defined]
