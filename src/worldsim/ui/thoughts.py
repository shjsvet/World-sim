"""Подготовка дневников правителей для интерфейса."""

from __future__ import annotations

from collections.abc import Iterable

from worldsim.core.faction import Faction
from worldsim.core.rulers import RulerThought

_ACTION_LABELS = {
    "build_academy": "Строительство академии",
    "recruit": "Набор армии",
    "extract_resource": "Добыча ресурсов",
    "redistribute_population": "Переселение",
    "propose_peace": "Предложение мира",
    "declare_war": "Объявление войны",
    "offer_trade": "Торговое предложение",
    "move_army": "Поход армии",
    "found_religion": "Новая религия",
    "issue_order": "Долгосрочный приказ",
    "hold": "Бездействие",
}


def action_label(action: str) -> str:
    """Человекочитаемое название действия."""
    return _ACTION_LABELS.get(action, action or "Бездействие")


def thoughts_by_faction(
    thoughts: Iterable[RulerThought],
    factions: Iterable[Faction],
) -> dict[int, tuple[RulerThought, ...]]:
    """Группирует мысли по фракциям, сортируя по году и id."""
    ordered = sorted(thoughts, key=lambda thought: (thought.year, thought.id))
    return {
        faction.id: tuple(thought for thought in ordered if thought.faction_id == faction.id)
        for faction in factions
    }


def _target_label(thought: RulerThought, target_name: str | None) -> str | None:
    """Название цели действия, если она известна."""
    if target_name:
        return target_name
    if thought.target_faction_id is not None:
        return f"фракция {thought.target_faction_id}"
    if thought.target_tile_id is not None:
        return f"тайл {thought.target_tile_id}"
    return None


def format_thought(
    thought: RulerThought,
    faction_name: str,
    target_name: str | None = None,
) -> str:
    """Форматирует одну мысль для markdown/UI."""
    lines = [
        f"**Год {thought.year} · {faction_name}**",
        "",
        f"**Действие:** {action_label(thought.action)}",
        "",
    ]
    if thought.action == "declare_war":
        target = _target_label(thought, target_name)
        if target is not None:
            lines.extend([f"**Нападает на:** {target}", ""])
    lines.append(thought.text)
    return "\n".join(lines)


def thoughts_to_markdown(
    thoughts: Iterable[RulerThought],
    factions: Iterable[Faction],
) -> str:
    """Собирает markdown-дневник по фракциям."""
    names = {faction.id: faction.name for faction in factions}
    grouped = thoughts_by_faction(thoughts, factions)
    lines = ["# Мысли правителей", ""]
    for faction_id, entries in grouped.items():
        if not entries:
            continue
        lines.append(f"## {names[faction_id]}")
        lines.append("")
        for thought in entries:
            lines.append(f"### Год {thought.year} — {action_label(thought.action)}")
            lines.append("")
            if thought.action == "declare_war":
                target = _target_label(
                    thought,
                    names.get(thought.target_faction_id)
                    if thought.target_faction_id is not None
                    else None,
                )
                if target is not None:
                    lines.append(f"**Нападает на:** {target}")
                    lines.append("")
            lines.append(thought.text)
            lines.append("")
    if len(lines) == 2:
        lines.append("_Мыслей пока нет._")
        lines.append("")
    return "\n".join(lines)
