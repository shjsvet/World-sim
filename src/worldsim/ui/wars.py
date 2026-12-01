"""Сводка текущих войн для интерфейса."""

from __future__ import annotations

from worldsim.core.state import WorldState


def war_rows(state: WorldState) -> list[dict[str, object]]:
    """Возвращает строки таблицы активных войн."""
    factions = {faction.id: faction for faction in state.factions}
    rows: list[dict[str, object]] = []
    for war in sorted(state.wars, key=lambda item: item.id):
        if not war.active:
            continue
        attacker = factions.get(war.attacker_id)
        defender = factions.get(war.defender_id)
        attack_power = attacker.military_power if attacker is not None else 0.0
        defense_power = defender.military_power if defender is not None else 0.0
        ratio = f"×{attack_power / defense_power:.2f}" if defense_power > 0 else "—"
        rows.append(
            {
                "Война": war.id,
                "Атакует": attacker.name if attacker is not None else f"Фракция {war.attacker_id}",
                "Защищается": (
                    defender.name if defender is not None else f"Фракция {war.defender_id}"
                ),
                "Силы атакующего": round(attack_power, 1),
                "Силы защитника": round(defense_power, 1),
                "Перевес": ratio,
                "Лет": max(0, state.year - war.started_year),
                "Захвачено атакующим": war.attacker_tiles_captured,
                "Захвачено защитником": war.defender_tiles_captured,
                "Битв": war.battles,
            }
        )
    return rows
