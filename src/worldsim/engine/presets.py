"""Единый набор правил для приложения и диагностики баланса."""

from __future__ import annotations

from worldsim.engine.rules import Rule
from worldsim.engine.rules.ai_ruler import AIRulerRule
from worldsim.engine.rules.army import ArmyMovementRule, FrontlineRule, OccupationRule
from worldsim.engine.rules.diplomacy import DiplomacyRule
from worldsim.engine.rules.economy import EconomyRule
from worldsim.engine.rules.expansion import ExpansionRule
from worldsim.engine.rules.extraction import ExtractionRule
from worldsim.engine.rules.magic import AcademyRule, MagicResearchRule, ManaCapRule, ManaRule
from worldsim.engine.rules.march import MarchRule
from worldsim.engine.rules.negotiation import NegotiationRule
from worldsim.engine.rules.orders import StandingOrderRule
from worldsim.engine.rules.population import PopulationGrowthRule
from worldsim.engine.rules.random_events import FamineRule, PlagueRule
from worldsim.engine.rules.religion import ReligionFoundingRule
from worldsim.engine.rules.social import HappinessRule, UnrestRule, UrbanizationRule
from worldsim.engine.rules.supply import InternalSupplyRule
from worldsim.engine.rules.trade import TradeRule
from worldsim.engine.rules.trade_offers import TradeOfferRule
from worldsim.engine.rules.war import WarResolutionRule
from worldsim.engine.rules.war_duration import WarDurationRule
from worldsim.engine.rules.war_fronts import WarFrontRule


def default_rules() -> list[Rule]:
    """Правила этапов 0–6 в порядке, который затем сортирует движок."""
    return [
        PlagueRule(),
        FamineRule(),
        PopulationGrowthRule(),
        ArmyMovementRule(),
        HappinessRule(),
        InternalSupplyRule(),
        UnrestRule(),
        UrbanizationRule(),
        ManaRule(),
        AcademyRule(),
        MagicResearchRule(),
        EconomyRule(),
        ExtractionRule(),
        ExpansionRule(),
        WarFrontRule(),
        FrontlineRule(),
        OccupationRule(),
        WarResolutionRule(),
        NegotiationRule(),
        WarDurationRule(),
        DiplomacyRule(),
        TradeRule(),
        AIRulerRule(),
        StandingOrderRule(),
        TradeOfferRule(),
        MarchRule(),
        ReligionFoundingRule(),
        ManaCapRule(),
    ]
