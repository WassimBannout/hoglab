"""Game flow: a single turn and a full game between two strategies."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from hoglab.engine.dice import Dice, make_fair_dice
from hoglab.engine.rules import (
    GOAL_SCORE,
    MAX_DICE,
    boar_brawl,
    sus_fuss,
    turn_score_from_roll,
)

Strategy = Callable[[int, int], int]


@dataclass(frozen=True)
class GameResult:
    score0: int
    score1: int
    turns: int

    @property
    def winner(self) -> int:
        return 0 if self.score0 >= self.score1 else 1


def take_turn(
    num_rolls: int,
    player_score: int,
    opponent_score: int,
    dice: Dice,
) -> int:
    """Simulate one turn and return the turn score.

    Applies Sow Sad and Boar Brawl. Sus Fuss is applied by :func:`play`
    after the turn score is added to the player's running total.
    """
    if not 0 <= num_rolls <= MAX_DICE:
        raise ValueError(f"num_rolls must be in [0, {MAX_DICE}], got {num_rolls}")
    if num_rolls == 0:
        return boar_brawl(player_score, opponent_score)
    rolls = [dice() for _ in range(num_rolls)]
    return turn_score_from_roll(rolls)


def play(
    strategy0: Strategy,
    strategy1: Strategy,
    dice: Dice | None = None,
    goal: int = GOAL_SCORE,
) -> GameResult:
    """Play one game; player 0 starts. Returns final scores and turn count."""
    if dice is None:
        dice = make_fair_dice()
    scores = [0, 0]
    who = 0
    turns = 0
    while scores[0] < goal and scores[1] < goal:
        strategy = strategy0 if who == 0 else strategy1
        n = strategy(scores[who], scores[1 - who])
        gained = take_turn(n, scores[who], scores[1 - who], dice)
        scores[who] = sus_fuss(scores[who] + gained)
        turns += 1
        who = 1 - who
    return GameResult(score0=scores[0], score1=scores[1], turns=turns)
