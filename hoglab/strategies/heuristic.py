"""Hand-crafted heuristic strategies."""

from __future__ import annotations

from hoglab.engine.rules import GOAL_SCORE, boar_brawl, sus_fuss
from hoglab.strategies.base import Strategy


def ThresholdStrategy(
    margin: int = 8,
    num_rolls: int = 6,
    name: str = "threshold",
) -> Strategy:
    """If Boar Brawl scores at least ``margin`` points, take it; else roll ``num_rolls``."""

    def pick(my: int, opp: int) -> int:
        return 0 if boar_brawl(my, opp) >= margin else num_rolls

    return Strategy(name=f"{name}(margin={margin},n={num_rolls})", pick=pick)


def SusFussAwareStrategy(
    margin: int = 8,
    num_rolls: int = 6,
) -> Strategy:
    """Like Threshold, but also takes Boar Brawl when it lands on a sus number
    that bumps to a prime closing the gap to the goal."""

    def pick(my: int, opp: int) -> int:
        brawl = boar_brawl(my, opp)
        new_brawl = sus_fuss(my + brawl)
        if new_brawl >= GOAL_SCORE:
            return 0
        if new_brawl - my >= margin:
            return 0
        return num_rolls

    return Strategy(name=f"sus-aware(margin={margin},n={num_rolls})", pick=pick)
