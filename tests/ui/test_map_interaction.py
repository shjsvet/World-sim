"""РўРµСЃС‚С‹ РІС‹Р±РѕСЂР° С‚Р°Р№Р»Р° РЅР° РєР°СЂС‚Рµ."""

from __future__ import annotations

from types import SimpleNamespace

from worldsim.ui.map_selection import selected_tile_id


def test_selected_tile_from_customdata() -> None:
    """customdata РёРјРµРµС‚ РїСЂРёРѕСЂРёС‚РµС‚ РЅР°Рґ РёРЅРґРµРєСЃРѕРј С‚РѕС‡РєРё."""
    event = SimpleNamespace(selection={"points": [{"customdata": [42], "point_index": 0}]})

    assert selected_tile_id(event, 100) == 42


def test_selected_tile_from_point_index() -> None:
    """Р‘РµР· customdata РёСЃРїРѕР»СЊР·СѓРµС‚СЃСЏ РёРЅРґРµРєСЃ С‚РѕС‡РєРё."""
    event = SimpleNamespace(selection={"points": [{"point_index": 7}]})

    assert selected_tile_id(event, 100) == 7


def test_selected_tile_is_none_without_selection() -> None:
    """РџСѓСЃС‚РѕРµ РІС‹РґРµР»РµРЅРёРµ РЅРµ РјРµРЅСЏРµС‚ С‚Р°Р№Р»."""
    assert selected_tile_id(SimpleNamespace(selection={"points": []}), 100) is None
    assert selected_tile_id(SimpleNamespace(selection=None), 100) is None
