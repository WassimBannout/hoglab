"""Game-theoretic optimal strategy backed by the value-iteration solver."""

from __future__ import annotations

from functools import cache

from hoglab.solver import SolverResult, solve
from hoglab.strategies.base import Strategy


@cache
def _default_solution() -> SolverResult:
    return solve()


def OptimalStrategy(result: SolverResult | None = None) -> Strategy:
    """Return a strategy backed by ``result`` (computes one if not provided)."""
    if result is None:
        result = _default_solution()
    policy = result.policy
    goal = result.goal

    def pick(my: int, opp: int) -> int:
        # Clamp into bounds; states at/above goal mean the game has ended,
        # but a strategy can be called with them in odd test setups.
        i = min(my, goal - 1)
        j = min(opp, goal - 1)
        return int(policy[i, j])

    return Strategy(name="optimal", pick=pick)
