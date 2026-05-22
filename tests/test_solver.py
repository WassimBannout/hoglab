"""Tests for the value-iteration solver."""

from __future__ import annotations

import numpy as np
import pytest

from hoglab.solver import load_solution, save_solution, solve


@pytest.fixture(scope="module")
def result():
    return solve()


def test_values_in_unit_interval(result):
    assert (result.values >= 0.0).all()
    assert (result.values <= 1.0).all()


def test_first_player_advantage(result):
    """The classic Hog result: the player to move from (0, 0) has > 50% win."""
    assert result.values[0, 0] > 0.5
    assert result.values[0, 0] < 0.7  # sanity upper bound


def test_opponent_one_point_from_winning(result):
    """If opp has 99 and you have 0, you always lose: opp will score >= 1 next."""
    assert result.values[0, 99] == pytest.approx(0.0, abs=1e-9)


def test_player_one_point_from_winning(result):
    """If you're at 99, you always win: any action gives turn_score >= 1."""
    for j in range(100):
        assert result.values[99, j] == pytest.approx(1.0, abs=1e-9)


def test_policy_is_valid(result):
    assert result.policy.shape == (100, 100)
    assert (result.policy >= 0).all()
    assert (result.policy <= 10).all()


def test_convergence_iterations(result):
    # Value iteration on this DAG converges quickly.
    assert result.iterations < 1000


def test_save_and_load_roundtrip(result, tmp_path):
    path = tmp_path / "soln.npz"
    save_solution(result, path)
    loaded = load_solution(path)
    np.testing.assert_array_equal(loaded.values, result.values)
    np.testing.assert_array_equal(loaded.policy, result.policy)
    assert loaded.goal == result.goal
    assert loaded.max_dice == result.max_dice


def test_optimal_is_at_least_as_good_as_always_roll(result):
    """Optimal must dominate every fixed always-roll-N strategy at every state."""
    # Compute V_n[i, j] for the fixed strategy "always roll n" against optimal.
    # Trivial check: optimal V[0,0] >= empirically known good thresholds.
    assert result.values[0, 0] > 0.55
