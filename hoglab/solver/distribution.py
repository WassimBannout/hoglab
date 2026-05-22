"""Probability distributions for the turn score.

For ``N >= 1`` fair dice, the turn score under Sow Sad is:

- ``1`` with probability ``1 - ((sides - 1) / sides)**N`` (at least one die rolls 1).
- ``k in {2*N, ..., 6*N}`` with probability ``((sides-1)/sides)**N`` times the
  probability that ``N`` dice independently uniform on ``{2, ..., sides}`` sum to ``k``.

The conditional sum-distribution is computed by polynomial convolution.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np


@lru_cache(maxsize=None)
def turn_score_distribution(num_dice: int, sides: int = 6) -> tuple[float, ...]:
    """Return a tuple ``p`` where ``p[k]`` is the probability of turn score ``k``.

    The tuple has length ``num_dice * sides + 1`` so ``p[0]`` is zero,
    ``p[1]`` is the Sow Sad probability, and ``p[2*num_dice .. num_dice*sides]``
    are the non-Sow-Sad outcomes.
    """
    if num_dice < 1:
        raise ValueError("num_dice must be >= 1 (use Boar Brawl for 0)")
    if sides < 2:
        raise ValueError("dice must have at least 2 sides")

    n = num_dice
    p_no_one = ((sides - 1) / sides) ** n
    p_one = 1.0 - p_no_one

    # Distribution of one die conditioned on result >= 2 (uniform on {2..sides}).
    base = np.zeros(sides + 1)
    base[2 : sides + 1] = 1.0 / (sides - 1)

    cond = base.copy()
    for _ in range(n - 1):
        cond = np.convolve(cond, base)

    # cond[k] = P(sum = k | all dice >= 2). Min k is 2n; max k is sides*n.
    total_len = n * sides + 1
    dist = np.zeros(total_len)
    dist[1] = p_one
    for k, p in enumerate(cond):
        if p > 0.0:
            dist[k] += p_no_one * p
    return tuple(dist.tolist())


def distribution_as_array(num_dice: int, sides: int = 6) -> np.ndarray:
    """Return the same distribution as a NumPy array."""
    return np.asarray(turn_score_distribution(num_dice, sides))
