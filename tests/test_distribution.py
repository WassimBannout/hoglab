"""Tests for the turn-score distribution."""

from __future__ import annotations

import math

import pytest

from hoglab.solver.distribution import turn_score_distribution


def test_one_die_uniform():
    dist = turn_score_distribution(1)
    # P(1..6) each = 1/6
    for k in range(1, 7):
        assert dist[k] == pytest.approx(1 / 6, rel=1e-9)


def test_two_dice_sow_sad():
    dist = turn_score_distribution(2)
    # P(sow sad) = 1 - (5/6)^2 = 11/36
    assert dist[1] == pytest.approx(11 / 36, rel=1e-9)


def test_distribution_sums_to_one():
    for n in range(1, 11):
        dist = turn_score_distribution(n)
        assert math.isclose(sum(dist), 1.0, abs_tol=1e-9)


def test_expected_value_two_dice():
    # E[score | 2 dice]: P(sow sad)*1 + P(no 1)*E[sum | no 1]
    # E[sum | no 1] = 2 * E[die | die in 2..6] = 2 * 4 = 8
    dist = turn_score_distribution(2)
    ev = sum(k * p for k, p in enumerate(dist))
    expected = 11 / 36 * 1 + 25 / 36 * 8
    assert ev == pytest.approx(expected, rel=1e-9)


def test_no_mass_below_two_when_no_sow_sad():
    # Outside k=1, the smallest non-zero index for N dice is 2N.
    for n in range(1, 11):
        dist = turn_score_distribution(n)
        for k in range(2, 2 * n):
            assert dist[k] == 0.0


def test_max_score_is_six_n():
    for n in range(1, 11):
        dist = turn_score_distribution(n)
        assert len(dist) == 6 * n + 1
        assert dist[-1] == pytest.approx((1 / 6) ** n, rel=1e-9)
