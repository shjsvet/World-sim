"""Диагностический отчёт баланса мира за выбранное число лет."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from worldsim.core.chronicle import Chronicle
from worldsim.core.state import WorldConfig, WorldState
from worldsim.engine.engine import SimulationEngine
from worldsim.engine.presets import default_rules
from worldsim.generator.world import create_world


@dataclass(frozen=True)
class FactionRow:
    """Строка отчёта по одной фракции."""

    faction_id: int
    name: str
    culture: str
    tiles: int
    population: int
    food_production: float
    food_consumption: float
    food_stockpile: float
    treasury: float
    army: float
    tech: float
    mana: int
    military_power: float


def _faction_rows(state: WorldState) -> list[FactionRow]:
    """Собирает показатели фракций из снимка."""
    rows: list[FactionRow] = []
    for faction in sorted(state.factions, key=lambda item: item.id):
        tiles = [tile for tile in state.map.tiles if tile.owner_id == faction.id]
        population = sum(tile.population for tile in tiles)
        production = sum(tile.food_output() for tile in tiles)
        rows.append(
            FactionRow(
                faction_id=faction.id,
                name=faction.name,
                culture=faction.culture,
                tiles=len(tiles),
                population=population,
                food_production=production,
                food_consumption=population * 0.5,
                food_stockpile=faction.food_stockpile,
                treasury=faction.treasury,
                army=faction.army_size,
                tech=faction.tech_level,
                mana=faction.mana_pool,
                military_power=faction.military_power,
            )
        )
    return rows


def build_report(
    *,
    seed: int = 42,
    size: int = 64,
    years: int = 200,
    factions: int = 4,
) -> str:
    """Прогоняет мир и возвращает markdown-отчёт."""
    config = WorldConfig(seed=seed, size=size, initial_factions=factions)
    engine = SimulationEngine(
        default_rules(),
        Chronicle(),
        initial_state=create_world(config),
    )
    territory_changes = 0
    for _ in range(years):
        before = tuple(tile.owner_id for tile in engine.state.map.tiles)
        engine.step()
        after = tuple(tile.owner_id for tile in engine.state.map.tiles)
        territory_changes += sum(
            1 for left, right in zip(before, after, strict=True) if left != right
        )

    state = engine.state
    rows = _faction_rows(state)
    lines = [
        f"# Баланс мира: seed {seed}, {size}×{size}, {years} лет",
        "",
        "## Фракции",
        "",
        "| Фракция | Культура | Тайлы | Население | Еда: произв. | "
        "Еда: потр. | Запас | Казна | Армия | Тех. | Мана | Мощь |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} | {row.culture} | {row.tiles} | {row.population} | "
            f"{row.food_production:.1f} | {row.food_consumption:.1f} | "
            f"{row.food_stockpile:.1f} | {row.treasury:.1f} | {row.army:.1f} | "
            f"{row.tech:.2f} | {row.mana} | {row.military_power:.1f} |"
        )

    active = [war for war in state.wars if war.active]
    lines.extend(
        [
            "",
            "## Войны",
            "",
            f"- Всего: {len(state.wars)}",
            f"- Активных: {len(active)}",
            f"- Смен владельца тайлов за прогон: {territory_changes}",
            "",
            "| Война | Атака → защита | Начало | Конец/сейчас | Длительность | Битв | Активна |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for war in state.wars:
        end = war.truce_until_year - 10 if war.truce_until_year is not None else state.year
        lines.append(
            f"| {war.id} | {war.attacker_id} → {war.defender_id} | "
            f"{war.started_year} | {end} | {max(0, end - war.started_year)} | "
            f"{war.battles} | {'да' if war.active else 'нет'} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    """CLI отчёта."""
    parser = argparse.ArgumentParser(description="Отчёт баланса WorldSim")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--size", type=int, default=64)
    parser.add_argument("--years", type=int, default=200)
    parser.add_argument("--factions", type=int, default=4)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    report = build_report(
        seed=args.seed,
        size=args.size,
        years=args.years,
        factions=args.factions,
    )
    if args.output is not None:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
