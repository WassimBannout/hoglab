"""Run head-to-head matches and round-robin tournaments between strategies."""

from __future__ import annotations

import math
from dataclasses import dataclass

from hoglab.engine import make_fair_dice, play
from hoglab.strategies import Strategy


@dataclass(frozen=True)
class MatchResult:
    """Aggregate results of N games between two strategies."""

    strategy0: str
    strategy1: str
    games: int
    wins0: int
    wins1: int
    avg_turns: float

    @property
    def win_rate0(self) -> float:
        return self.wins0 / self.games

    @property
    def wilson_ci(self) -> tuple[float, float]:
        """95% Wilson confidence interval for ``win_rate0``."""
        return wilson_interval(self.wins0, self.games)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def head_to_head(
    s0: Strategy,
    s1: Strategy,
    games: int = 1000,
    seed: int = 0,
    swap_sides: bool = True,
) -> MatchResult:
    """Run ``games`` games between ``s0`` and ``s1``.

    If ``swap_sides`` is ``True``, half the games are played with each player
    going first, which removes first-mover bias from the win rate.
    """
    wins0 = 0
    wins1 = 0
    total_turns = 0
    for g in range(games):
        if swap_sides and g % 2 == 1:
            a, b = s1, s0
        else:
            a, b = s0, s1
        result = play(a, b, dice=make_fair_dice(seed=seed + g))
        if result.score0 >= 100:
            winner_is_a = True
        else:
            winner_is_a = False
        if swap_sides and g % 2 == 1:
            # a is s1, b is s0
            if winner_is_a:
                wins1 += 1
            else:
                wins0 += 1
        else:
            if winner_is_a:
                wins0 += 1
            else:
                wins1 += 1
        total_turns += result.turns
    return MatchResult(
        strategy0=s0.name,
        strategy1=s1.name,
        games=games,
        wins0=wins0,
        wins1=wins1,
        avg_turns=total_turns / games,
    )


def round_robin(
    strategies: list[Strategy],
    games: int = 1000,
    seed: int = 0,
    swap_sides: bool = True,
) -> list[MatchResult]:
    """Play every pair (including self-play) and return all match results."""
    results = []
    for i, s0 in enumerate(strategies):
        for j, s1 in enumerate(strategies):
            if j < i:
                continue
            results.append(
                head_to_head(s0, s1, games=games, seed=seed + i * 100 + j, swap_sides=swap_sides)
            )
    return results
