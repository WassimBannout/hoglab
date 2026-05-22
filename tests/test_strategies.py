"""Tests for the strategy zoo."""

from __future__ import annotations

import pytest

from hoglab.engine import play, make_fair_dice
from hoglab.strategies import (
    AlwaysRoll,
    OptimalStrategy,
    RandomStrategy,
    SusFussAwareStrategy,
    ThresholdStrategy,
)


def test_always_roll_returns_n():
    s = AlwaysRoll(5)
    assert s(0, 0) == 5
    assert s(50, 99) == 5
    assert s.name == "always-5"


def test_always_roll_bounds():
    with pytest.raises(ValueError):
        AlwaysRoll(11)
    with pytest.raises(ValueError):
        AlwaysRoll(-1)


def test_random_in_bounds():
    s = RandomStrategy(seed=42)
    for _ in range(50):
        n = s(0, 0)
        assert 0 <= n <= 10


def test_threshold_takes_brawl_when_strong():
    s = ThresholdStrategy(margin=8, num_rolls=6)
    # opp tens 9, my ones 0 → brawl = 27, take it
    assert s(50, 90) == 0
    # opp tens 0, my ones 0 → brawl = 1, don't take it
    assert s(0, 0) == 6


def test_sus_aware_takes_winning_brawl():
    s = SusFussAwareStrategy(margin=99, num_rolls=6)
    # From 95, opp 0: brawl = max(1, 3*|0-5|) = 15 → new=110 → would win... wait
    # let's pick a case where brawl bumps via sus_fuss to >= 100
    # my=91, opp=80: brawl = 3*|8-1| = 21, new=112. Sus_fuss(112)=? 112 = 2^4 * 7
    # → factors 1,2,4,7,8,14,16,28,56,112 = 10 factors, not sus. 112 >= 100 win.
    assert s(91, 80) == 0


def test_optimal_plays_full_game():
    # Sanity: optimal vs always-4 should mostly win player 0 over many games.
    optimal = OptimalStrategy()
    baseline = AlwaysRoll(4)
    wins0 = 0
    games = 200
    for seed in range(games):
        result = play(optimal, baseline, dice=make_fair_dice(seed=seed))
        if result.score0 >= 100:
            wins0 += 1
    assert wins0 / games > 0.55  # optimal should beat always-4 going first


def test_strategy_dataclass_callable():
    s = AlwaysRoll(3)
    # Should be callable
    assert callable(s)
    assert s(0, 0) == 3
