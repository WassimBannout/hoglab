"""Baseline strategies: always-roll-N and uniform random."""

from __future__ import annotations

import random

from hoglab.engine.rules import MAX_DICE
from hoglab.strategies.base import Strategy


def AlwaysRoll(n: int) -> Strategy:
    if not 0 <= n <= MAX_DICE:
        raise ValueError(f"n must be in [0, {MAX_DICE}]")
    return Strategy(name=f"always-{n}", pick=lambda s, o: n)


def RandomStrategy(seed: int | None = None) -> Strategy:
    rng = random.Random(seed)
    return Strategy(name="random", pick=lambda s, o: rng.randint(0, MAX_DICE))
