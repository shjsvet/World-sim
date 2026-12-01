"""Интеграционный сценарий истории версий."""

from __future__ import annotations

from pathlib import Path

from worldsim.core.chronicle import Chronicle
from worldsim.core.state import WorldConfig
from worldsim.engine.engine import SimulationEngine
from worldsim.engine.presets import default_rules
from worldsim.generator.world import create_world
from worldsim.ui.history import checkout_snapshot, diff_to_parent
from worldsim.vcs.repo import WorldRepo


def test_commit_checkout_and_diff(tmp_path: Path) -> None:
    """Можно создать коммиты, вернуться назад и посчитать изменения."""
    repo = WorldRepo(tmp_path)
    chronicle = Chronicle()
    engine = SimulationEngine(
        default_rules(),
        chronicle,
        initial_state=create_world(WorldConfig(seed=11, size=16, initial_factions=3)),
    )
    first = repo.commit(engine.state, "старт", branch="main", chronicle=chronicle)
    engine.run(5)
    second = repo.commit(engine.state, "через 5", branch="main", chronicle=chronicle)
    engine.run(5)
    third = repo.commit(engine.state, "через 10", branch="main", chronicle=chronicle)

    assert [commit.year for commit in repo.log()] == [10, 5, 0]
    assert diff_to_parent(repo, third).years == (5, 10)

    old_state, _old_chronicle = checkout_snapshot(repo, first.id)
    assert old_state.year == 0
    assert repo.current_branch() == "detached"
    assert len(repo.log()) == 1

    repo.checkout_branch("main")
    assert repo.head() is not None
    assert repo.head().year == 10
    assert repo.current_branch() == "main"

    again, _ = checkout_snapshot(repo, second.id)
    assert again.year == 5
    repo.checkout_branch("main")
    assert repo.head() is not None
    assert repo.head().year == 10
