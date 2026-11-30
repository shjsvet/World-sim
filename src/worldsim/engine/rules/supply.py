"""Внутреннее перераспределение ресурсов между тайлами фракции."""

from __future__ import annotations

from dataclasses import dataclass

from worldsim.core.geography import ResourceType
from worldsim.core.state import WorldState
from worldsim.engine.rules import RuleOutcome, StepContext, TileUpdate

SUPPLY_INTERVAL = 5
SUPPLY_SHARE = 0.2
SUPPLY_MAX = 10.0
LOW_RESOURCE = 5.0
HIGH_UNREST = 50.0
UNREST_RELIEF = 5.0
HAPPINESS_RELIEF = 2.0


@dataclass(frozen=True)
class SupplyTransfer:
    """Плановая поставка ресурса между двумя тайлами одной фракции."""

    source_id: int
    target_id: int
    amount: float
    resource_type: ResourceType
    reason: str
    unrest_after: float
    happiness_after: float


def plan_supplies(state: WorldState) -> tuple[SupplyTransfer, ...]:
    """Строит план поставок, не меняя снимок."""
    amounts = {tile.id: tile.resource_amount for tile in state.map.tiles}
    resource_types = {tile.id: tile.resource_type for tile in state.map.tiles}
    transfers: list[SupplyTransfer] = []

    for tile in state.map.tiles:
        if tile.owner_id is None or not tile.is_land:
            continue
        if tile.resource_amount >= LOW_RESOURCE and tile.unrest <= HIGH_UNREST:
            continue
        sources = [
            neighbor
            for neighbor in state.map.neighbors(tile.x, tile.y)
            if neighbor.owner_id == tile.owner_id
            and neighbor.resource_type is not ResourceType.NONE
            and (
                tile.resource_type is ResourceType.NONE
                or neighbor.resource_type is tile.resource_type
            )
            and amounts[neighbor.id] > amounts[tile.id]
        ]
        if not sources:
            continue
        source = max(sources, key=lambda item: (amounts[item.id], -item.id))
        transfer = min(
            SUPPLY_MAX,
            amounts[source.id] * SUPPLY_SHARE,
            amounts[source.id] - amounts[tile.id],
        )
        if transfer <= 0.0:
            continue
        amounts[tile.id] += transfer
        amounts[source.id] -= transfer
        if tile.resource_type is ResourceType.NONE:
            resource_types[tile.id] = source.resource_type
        unrest_after = (
            max(0.0, tile.unrest - UNREST_RELIEF) if tile.unrest > HIGH_UNREST else tile.unrest
        )
        happiness_after = (
            min(100.0, tile.happiness + HAPPINESS_RELIEF)
            if tile.unrest > HIGH_UNREST
            else tile.happiness
        )
        transfers.append(
            SupplyTransfer(
                source_id=source.id,
                target_id=tile.id,
                amount=transfer,
                resource_type=resource_types[tile.id],
                reason=(
                    "мало ресурса"
                    if tile.resource_amount < LOW_RESOURCE
                    else "высокое недовольство"
                ),
                unrest_after=unrest_after,
                happiness_after=happiness_after,
            )
        )
    return tuple(transfers)


class InternalSupplyRule:
    """Раз в 5 лет направляет ресурсы соседям с нуждой или недовольством."""

    name = "internal_supply"
    priority = 12

    def apply(self, state: WorldState, ctx: StepContext) -> RuleOutcome:
        """Применяет план поставок без записи событий в летопись."""
        if ctx.year % SUPPLY_INTERVAL != 0:
            return RuleOutcome()
        transfers = plan_supplies(state)
        if not transfers:
            return RuleOutcome()
        amounts = {tile.id: tile.resource_amount for tile in state.map.tiles}
        resource_types = {tile.id: tile.resource_type for tile in state.map.tiles}
        social: dict[int, tuple[float, float]] = {}
        touched: set[int] = set()
        for transfer in transfers:
            amounts[transfer.source_id] -= transfer.amount
            amounts[transfer.target_id] += transfer.amount
            resource_types[transfer.target_id] = transfer.resource_type
            social[transfer.target_id] = (
                transfer.unrest_after,
                transfer.happiness_after,
            )
            touched.update({transfer.source_id, transfer.target_id})
        updates: list[TileUpdate] = []
        for tile_id in sorted(touched):
            tile = state.map.by_id(tile_id)
            unrest, happiness = social.get(tile_id, (tile.unrest, tile.happiness))
            updates.append(
                TileUpdate(
                    tile_id=tile_id,
                    resource_amount=amounts[tile_id],
                    resource_type=resource_types[tile_id],
                    unrest=unrest,
                    happiness=happiness,
                )
            )
        return RuleOutcome(tile_updates=tuple(updates))
