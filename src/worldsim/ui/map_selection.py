"""Разбор выбора тайла на карте без зависимости от Streamlit."""

from __future__ import annotations


def selected_tile_id(event: object, tile_count: int) -> int | None:
    """Извлекает id тайла из события выбора Plotly."""
    selection = getattr(event, "selection", None)
    if selection is None:
        return None
    if isinstance(selection, dict):
        points = selection.get("points", [])
    else:
        points = getattr(selection, "points", [])
    if not points:
        return None
    point = points[0]
    if not isinstance(point, dict):
        return None
    customdata = point.get("customdata")
    value = customdata[0] if isinstance(customdata, (list, tuple)) and customdata else customdata
    if isinstance(value, int) and 0 <= value < tile_count:
        return value
    index = point.get("point_index")
    if isinstance(index, int) and 0 <= index < tile_count:
        return index
    return None
