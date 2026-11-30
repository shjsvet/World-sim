"""Ограничение длительности войн и принудительный мир."""

from __future__ import annotations

from worldsim.core.diplomacy import MIN_WAR_YEARS, War
from worldsim.core.events import Event, EventType
from worldsim.core.state import WorldState
from worldsim.engine.rules import FactionUpdate, RuleOutcome, StepContext

TRUCE_YEARS = 10
PEACE_MORALE_BONUS = 0.05
PEACE_AGGRESSION_DROP = 0.05


class WarDurationRule:
    """Закрывает затянувшиеся войны через 5–7 лет."""

    name = "war_duration"
    priority = 29

    def apply(self, state: WorldState, ctx: StepContext) -> RuleOutcome:
        """Ставит перемирие, если срок войны исчерпан."""
        wars: list[War] = []
        events: list[Event] = []
        faction_updates: list[FactionUpdate] = []
        factions = {faction.id: faction for faction in state.factions}
        changed = False

        for war in state.wars:
            target_years = MIN_WAR_YEARS + war.id % 3
            if not war.active:
                wars.append(war)
                continue
            duration = ctx.year - war.started_year
            attacker = factions.get(war.attacker_id)
            defender = factions.get(war.defender_id)
            decisive = False
            if (
                duration >= MIN_WAR_YEARS
                and attacker is not None
                and defender is not None
                and max(attacker.army_size, defender.army_size) > 0
            ):
                weaker = min(attacker.army_size, defender.army_size)
                stronger = max(attacker.army_size, defender.army_size)
                decisive = weaker <= stronger * 0.25
            if duration < target_years and not decisive:
                wars.append(war)
                continue

            wars.append(
                war.model_copy(
                    update={
                        "active": False,
                        "truce_until_year": ctx.year + TRUCE_YEARS,
                    }
                )
            )
            changed = True
            reason = "по сроку" if duration >= target_years else "по разгрому"
            events.append(
                Event(
                    id=0,
                    year=ctx.year,
                    type=EventType.PEACE_TREATY,
                    summary=(
                        f"Война {war.id} завершена {reason}: {war.attacker_id} и {war.defender_id}"
                    ),
                    faction_ids=(war.attacker_id, war.defender_id),
                    severity=1.0,
                )
            )
            for faction_id in (war.attacker_id, war.defender_id):
                faction = factions.get(faction_id)
                if faction is None:
                    continue
                faction_updates.append(
                    FactionUpdate(
                        faction_id=faction_id,
                        changes={
                            "morale": min(1.0, faction.morale + PEACE_MORALE_BONUS),
                            "aggressiveness": max(
                                0.0,
                                faction.aggressiveness - PEACE_AGGRESSION_DROP,
                            ),
                        },
                    )
                )

        return RuleOutcome(
            faction_updates=tuple(faction_updates),
            events=tuple(events),
            wars=tuple(wars) if changed else None,
        )
