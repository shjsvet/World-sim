"""Оркестратор ИИ-года: решения правителей, шаг движка и мысли."""

from __future__ import annotations

from worldsim.ai.client import LLMClient
from worldsim.ai.diplomacy_chat import DiplomacyChat
from worldsim.ai.ruler import LLMRuler, RulerAction, RulerDecision, fallback_decision
from worldsim.core.faction import Faction
from worldsim.core.rulers import DiplomaticMessage, MessageKind, RulerThought
from worldsim.core.state import WorldState
from worldsim.engine.engine import SimulationEngine
from worldsim.engine.rules import AICommand


class AIRulerOrchestrator:
    """Проводит один год с решениями ИИ-правителей.

    Без клиента используется детерминированный fallback: сеть не нужна,
    симуляция остаётся воспроизводимой.
    """

    def __init__(
        self,
        client: LLMClient | None = None,
        *,
        auto_chat: bool = False,
    ) -> None:
        self._client = client
        self._ruler = LLMRuler(client) if client is not None else None
        self._auto_chat_enabled = auto_chat

    def run_year(self, engine: SimulationEngine) -> WorldState:
        """Принимает решения, выполняет шаг и записывает мысли правителей."""
        state = engine.state
        profiles = {profile.faction_id: profile for profile in state.rulers}
        commands: list[AICommand] = []
        thoughts: list[RulerThought] = []
        next_thought_id = max((thought.id for thought in state.thoughts), default=-1) + 1
        messages = list(self._auto_chat(state)) if self._auto_chat_enabled else []

        for faction in state.factions:
            profile = profiles.get(faction.id)
            if profile is None:
                continue
            if state.year % profile.decision_interval != 0:
                continue
            decision = self._decide(state, faction)
            commands.append(AICommand(faction_id=faction.id, decision=decision))
            target_faction_id: int | None = None
            if decision.target_tile_id is not None and 0 <= decision.target_tile_id < len(
                state.map.tiles
            ):
                target_faction_id = state.map.by_id(decision.target_tile_id).owner_id
            thoughts.append(
                RulerThought(
                    id=next_thought_id,
                    faction_id=faction.id,
                    year=state.year,
                    text=decision.thought,
                    action=decision.action.value,
                    target_tile_id=decision.target_tile_id,
                    target_faction_id=target_faction_id,
                )
            )
            next_thought_id += 1
            if decision.action is RulerAction.PROPOSE_PEACE:
                offer = _peace_offer(state, faction)
                if offer is not None:
                    messages.append(offer)

        if messages:
            start_id = (
                max(
                    (message.id for message in state.diplomatic_messages),
                    default=-1,
                )
                + 1
            )
            messages = [
                message.model_copy(update={"id": start_id + index})
                for index, message in enumerate(messages)
            ]
            engine.record_messages(tuple(messages))

        engine.queue_decisions(commands)
        engine.step()
        if thoughts:
            engine.record_thoughts(_with_peace_status(thoughts, engine.state))
        return engine.state

    def _auto_chat(self, state: WorldState) -> tuple[DiplomaticMessage, ...]:
        """Раз в три года открывает канал между двумя фракциями."""
        if len(state.factions) < 2 or state.year % 3 != 0:
            return ()
        if any(message.year == state.year for message in state.diplomatic_messages):
            return ()
        pair = _dialogue_pair(state)
        if pair is None:
            return ()
        sender, recipient, topic = pair
        return DiplomacyChat(self._client).open_channel(sender, recipient, topic, state)

    def open_channel(
        self,
        engine: SimulationEngine,
        sender_id: int,
        recipient_id: int,
        topic: str = "peace",
    ) -> tuple[DiplomaticMessage, ...]:
        """Открывает канал между двумя фракциями и сохраняет сообщение."""
        state = engine.state
        factions = {faction.id: faction for faction in state.factions}
        try:
            sender = factions[sender_id]
            recipient = factions[recipient_id]
        except KeyError as exc:
            raise ValueError("фракция отсутствует в снимке") from exc
        messages = DiplomacyChat(self._client).open_channel(sender, recipient, topic, state)
        engine.record_messages(messages)
        return messages

    def _decide(self, state: WorldState, faction: Faction) -> RulerDecision:
        """Выбирает LLM или fallback для фракции."""
        if self._ruler is not None:
            return self._ruler.decide(state, faction)
        return fallback_decision(state, faction)


def _dialogue_pair(
    state: WorldState,
) -> tuple[Faction, Faction, str] | None:
    """Выбирает пару для автоматической переписки и тему."""
    factions = sorted(state.factions, key=lambda faction: faction.id)
    for war in state.wars:
        if not war.active:
            continue
        first = next((item for item in factions if item.id == war.attacker_id), None)
        second = next((item for item in factions if item.id == war.defender_id), None)
        if first is not None and second is not None:
            return first, second, "peace"
    for first in factions:
        for second in factions:
            if first.id == second.id:
                continue
            if first.food_stockpile > second.food_stockpile + 40:
                return first, second, "trade"
    if len(factions) >= 2:
        return factions[0], factions[1], "offer"
    return None


def _peace_offer(
    state: WorldState,
    faction: Faction,
) -> DiplomaticMessage | None:
    """Создаёт предложение мира текущему противнику."""
    for war in state.wars:
        if not war.active or faction.id not in {war.attacker_id, war.defender_id}:
            continue
        recipient_id = war.defender_id if war.attacker_id == faction.id else war.attacker_id
        return DiplomaticMessage(
            id=0,
            year=state.year,
            sender_id=faction.id,
            recipient_id=recipient_id,
            kind=MessageKind.PEACE,
            text="Предлагаю мир: война истощает обе стороны.",
        )
    return None


def _with_peace_status(
    thoughts: list[RulerThought],
    state: WorldState,
) -> tuple[RulerThought, ...]:
    """Добавляет в мысли результат мирного предложения того же года."""
    statuses: dict[tuple[int, int], bool | None] = {}
    for message in state.diplomatic_messages:
        if message.kind is MessageKind.PEACE:
            statuses[(message.sender_id, message.year)] = message.accepted
    updated: list[RulerThought] = []
    for thought in thoughts:
        key = (thought.faction_id, thought.year)
        if thought.action != "propose_peace" or key not in statuses:
            updated.append(thought)
            continue
        accepted = statuses[key]
        label = "принято" if accepted else "отказано"
        text = f"{thought.text[:850]}\n\n**Мирный договор:** {label}"
        updated.append(thought.model_copy(update={"text": text}))
    return tuple(updated)
