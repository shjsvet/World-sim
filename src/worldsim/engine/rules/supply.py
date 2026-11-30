"""Внутреннее перераспределение ресурсов между тайлами фракции."""

from __future__ import annotations

from worldsim.core.events import Event, EventType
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


class InternalSupplyRule:
    """Раз в 5 лет направляет ресурсы соседям с нуждой или недовольством."""

    name = "internal_supply"
    priority = 12

    def apply(self, state: WorldState, ctx: StepContext) -> RuleOutcome:
        """Перераспределяет ресурс от богатого соседа к нуждающемуся."""
        if ctx.year % SUPPLY_INTERVAL != 0:
            return RuleOutcome()
        amounts = {tile.id: tile.resource_amount for tile in state.map.tiles}
        resource_types = {tile.id: tile.resource_type for tile in state.map.tiles}
        social: dict[int, tuple[float, float]] = {}
        touched: set[int] = set()
        events: list[Event] = []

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
            touched.update({tile.id, source.id})
            if tile.unrest > HIGH_UNREST:
                social[tile.id] = (
                    max(0.0, tile.unrest - UNREST_RELIEF),
                    min(100.0, tile.happiness + HAPPINESS_RELIEF),
                )
            events.append(
                Event(
                    id=0,
                    year=ctx.year,
                    type=EventType.CUSTOM,
                    summary=(
                        f"Внутренние поставки: {transfer:.1f} ресурса "
                        f"из тайла {source.id} в тайл {tile.id}"
                    ),
                    tile_ids=(source.id, tile.id),
                    faction_ids=(tile.owner_id,),
                    severity=0.2,
                )
            )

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
        return RuleOutcome(
            tile_updates=tuple(updates),
            events=tuple(events),
        )
