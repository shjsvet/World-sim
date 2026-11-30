"""Дополнительные фронты: несколько боёв за год в активной войне."""

from __future__ import annotations

from worldsim.core.geography import RegionData
from worldsim.core.state import WorldState
from worldsim.engine.rules import BattleRequest, RuleOutcome, StepContext

FRONTS_PER_WAR = 3


class WarFrontRule:
    """Создаёт несколько заявок на бой по границе активной войны."""

    name = "war_fronts"
    priority = 11

    def apply(self, state: WorldState, ctx: StepContext) -> RuleOutcome:
        """Добавляет до трёх пограничных заявок на каждую активную войну."""
        existing = {
            (battle.attacker_id, battle.defender_id, battle.tile_id)
            for battle in ctx.pending_battles
        }
        for war in sorted(state.wars, key=lambda item: item.id):
            if not war.active:
                continue
            if self._at_truce(state, war.attacker_id, war.defender_id):
                continue
            targets = self._border_targets(state, war.attacker_id, war.defender_id)
            for target in targets[:FRONTS_PER_WAR]:
                key = (war.attacker_id, war.defender_id, target.id)
                if key in existing:
                    continue
                ctx.pending_battles.append(
                    BattleRequest(
                        attacker_id=war.attacker_id,
                        defender_id=war.defender_id,
                        tile_id=target.id,
                    )
                )
                existing.add(key)
        return RuleOutcome()

    @staticmethod
    def _border_targets(
        state: WorldState,
        attacker_id: int,
        defender_id: int,
    ) -> list[RegionData]:
        """Возвращает пограничные тайлы защитника в детерминированном порядке."""
        targets: dict[int, RegionData] = {}
        for tile in state.map.tiles:
            if tile.owner_id != attacker_id:
                continue
            for neighbor in state.map.neighbors(tile.x, tile.y):
                if neighbor.owner_id == defender_id and neighbor.is_land:
                    targets[neighbor.id] = neighbor
        return sorted(targets.values(), key=lambda tile: (tile.id,))

    @staticmethod
    def _at_truce(state: WorldState, first_id: int, second_id: int) -> bool:
        """Проверяет действующее перемирие."""
        for war in state.wars:
            if {war.attacker_id, war.defender_id} != {first_id, second_id}:
                continue
            if war.active:
                return False
            if war.truce_until_year is not None and war.truce_until_year >= state.year:
                return True
        return False
