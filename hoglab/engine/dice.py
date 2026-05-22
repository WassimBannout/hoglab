"""Dice abstractions.

A ``Dice`` is any zero-argument callable that returns a positive integer.
``FairDice`` is the default; ``FixedDice`` replays a deterministic sequence and
is used throughout the test suite to keep games reproducible.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable

Dice = Callable[[], int]


class FairDice:
    """A standard fair die with a given number of sides."""

    def __init__(self, sides: int = 6, seed: int | None = None) -> None:
        if sides < 2:
            raise ValueError("dice must have at least 2 sides")
        self.sides = sides
        self._rng = random.Random(seed)

    def __call__(self) -> int:
        return self._rng.randint(1, self.sides)


class FixedDice:
    """Replays a fixed sequence of outcomes; for deterministic tests."""

    def __init__(self, outcomes: Iterable[int]) -> None:
        self._outcomes = list(outcomes)
        self._idx = 0

    def __call__(self) -> int:
        if self._idx >= len(self._outcomes):
            raise RuntimeError("FixedDice ran out of outcomes")
        value = self._outcomes[self._idx]
        self._idx += 1
        return value


def make_fair_dice(sides: int = 6, seed: int | None = None) -> Dice:
    return FairDice(sides=sides, seed=seed)
