"""Tournament arena tests."""

from __future__ import annotations

import pytest

from hoglab.strategies import AlwaysRoll, OptimalStrategy, RandomStrategy
from hoglab.tournament import head_to_head, round_robin, wilson_interval


def test_wilson_basic():
    # Bounds make sense
    low, high = wilson_interval(50, 100)
    assert 0.0 < low < 0.5
    assert 0.5 < high < 1.0

    # Empty
    assert wilson_interval(0, 0) == (0.0, 1.0)

    # Exact extremes
    low, high = wilson_interval(100, 100)
    assert low > 0.9
    assert high == pytest.approx(1.0)


def test_head_to_head_accounts_correctly():
    r = head_to_head(AlwaysRoll(4), AlwaysRoll(4), games=200, swap_sides=True)
    assert r.games == 200
    assert r.wins0 + r.wins1 == 200
    # Symmetric strategies with swap_sides should be ~50/50
    assert 0.35 < r.win_rate0 < 0.65


def test_optimal_beats_random():
    r = head_to_head(OptimalStrategy(), RandomStrategy(seed=0), games=300)
    assert r.win_rate0 > 0.80


def test_optimal_dominates_always_roll():
    """Optimal strategy must beat every fixed always-roll-N strategy."""
    optimal = OptimalStrategy()
    for n in [2, 4, 6, 8]:
        r = head_to_head(optimal, AlwaysRoll(n), games=300)
        assert r.win_rate0 > 0.55, f"optimal lost to always-{n}: {r.win_rate0}"


def test_round_robin_pairings():
    strats = [AlwaysRoll(4), AlwaysRoll(6), RandomStrategy(seed=1)]
    results = round_robin(strats, games=80)
    # 3 strategies → 3 + 2 + 1 = 6 pairings (including self)
    assert len(results) == 6
