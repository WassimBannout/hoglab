"""Strategy protocol.

A strategy is any callable ``(my_score, opponent_score) -> num_dice``. The
:class:`Strategy` dataclass adds a ``name`` for display in tournaments and
visualizations.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Strategy:
    """A named strategy. Instances are callable."""

    name: str
    pick: Callable[[int, int], int]

    def __call__(self, my_score: int, opp_score: int) -> int:
        return self.pick(my_score, opp_score)
