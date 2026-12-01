"""Тесты обязательного ответа на мирные предложения."""

from __future__ import annotations

from worldsim.core.chronicle import Chronicle
from worldsim.core.diplomacy import War
from worldsim.core.rulers import DiplomaticMessage, MessageKind
from worldsim.core.state import WorldConfig, WorldState
from worldsim.engine.engine import SimulationEngine
from worldsim.engine.rules.negotiation import NegotiationRule
from worldsim.generator.world import create_world


def make_state(
    *,
    attacker_army: float,
    defender_army: float,
) -> tuple[WorldState, DiplomaticMessage]:
    """Создаёт мир с активной войной и мирным предложением."""
    state = create_world(WorldConfig(seed=5, size=8, initial_factions=2))
    attacker, defender = state.factions
    state = state.evolve(
        factions=(
            attacker.evolve(army_size=attacker_army, morale=0.8),
            defender.evolve(army_size=defender_army, morale=0.8),
        ),
        wars=(
            War(
                id=0,
                attacker_id=attacker.id,
                defender_id=defender.id,
                started_year=0,
            ),
        ),
    )
    message = DiplomaticMessage(
        id=0,
        year=0,
        sender_id=attacker.id,
        recipient_id=defender.id,
        kind=MessageKind.PEACE,
        text="Предлагаю мир.",
    )
    return state, message


def test_peace_offer_is_accepted_in_same_step() -> None:
    """Слабый защитник принимает мир в том же году."""
    state, message = make_state(attacker_army=100.0, defender_army=10.0)
    engine = SimulationEngine([NegotiationRule()], Chronicle(), initial_state=state)
    engine.record_messages((message,))

    updated = engine.step()

    assert updated.wars[0].active is False
    assert updated.diplomatic_messages[0].accepted is True


def test_peace_offer_is_rejected_in_same_step() -> None:
    """Сильный защитник отказывает в том же году."""
    state, message = make_state(attacker_army=10.0, defender_army=100.0)
    engine = SimulationEngine([NegotiationRule()], Chronicle(), initial_state=state)
    engine.record_messages((message,))

    updated = engine.step()

    assert updated.wars[0].active is True
    assert updated.diplomatic_messages[0].accepted is False
