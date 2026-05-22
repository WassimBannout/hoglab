"""Core rules of Hog.

Pure functions implementing the three special rules:

- **Sow Sad** — if any die rolls a 1, the turn score is 1.
- **Boar Brawl** — rolling zero dice scores ``max(1, 3 * |opp_tens - my_ones|)``.
- **Sus Fuss** — if a score has exactly 3 or 4 factors, it becomes the next prime.
"""

from __future__ import annotations

GOAL_SCORE = 100
MAX_DICE = 10


def _ones_digit(n: int) -> int:
    return n % 10


def _tens_digit(n: int) -> int:
    return (n // 10) % 10


def turn_score_from_roll(rolls: list[int]) -> int:
    """Apply the Sow Sad rule to a list of dice outcomes."""
    if any(r == 1 for r in rolls):
        return 1
    return sum(rolls)


def boar_brawl(player_score: int, opponent_score: int) -> int:
    """Turn score when the player rolls zero dice."""
    return max(1, 3 * abs(_tens_digit(opponent_score) - _ones_digit(player_score)))


def _factor_count(n: int) -> int:
    if n < 1:
        return 0
    count = 0
    i = 1
    while i * i <= n:
        if n % i == 0:
            count += 1
            if i != n // i:
                count += 1
        i += 1
    return count


def is_sus(n: int) -> bool:
    """A score is sus if it has exactly 3 or 4 factors."""
    return _factor_count(n) in (3, 4)


def next_prime(n: int) -> int:
    """Smallest prime strictly greater than ``n``."""
    candidate = n + 1
    while _factor_count(candidate) != 2:
        candidate += 1
    return candidate


def sus_fuss(score: int) -> int:
    """If ``score`` is sus, bump to the next prime; otherwise return as-is."""
    return next_prime(score) if is_sus(score) else score
