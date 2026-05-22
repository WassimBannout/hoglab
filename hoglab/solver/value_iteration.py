"""Value iteration for the Hog Markov Decision Process.

State
    A pair ``(i, j)`` of integer scores with ``0 <= i, j < GOAL``. ``V[i, j]``
    is the probability that the **player to move** (currently at score ``i``)
    wins, given the opponent is at score ``j``.

Bellman equation
    For each non-terminal state ``(i, j)`` and action ``N`` (number of dice):

        Q(i, j, N) = sum_k P(turn_score=k | N) * payoff(i, j, k)

    where ``payoff(i, j, k)`` is ``1`` if ``sus_fuss(i+k) >= GOAL`` (immediate
    win), otherwise ``1 - V[j, sus_fuss(i+k)]`` because the opponent is now
    "the player to move" and our win probability is the complement of theirs.

    The action ``N = 0`` uses Boar Brawl, which is **deterministic** but
    depends on ``j``.

    The optimal value satisfies ``V[i, j] = max_N Q(i, j, N)``.

Convergence
    Each turn strictly increases one player's score by at least 1, so the
    underlying game DAG is finite. Value iteration converges to the unique
    fixed point at machine precision in a few dozen sweeps.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from hoglab.engine.rules import GOAL_SCORE, MAX_DICE, boar_brawl, sus_fuss
from hoglab.solver.distribution import distribution_as_array


@dataclass(frozen=True)
class SolverResult:
    values: np.ndarray
    policy: np.ndarray
    goal: int = GOAL_SCORE
    max_dice: int = MAX_DICE
    iterations: int = 0


def _sus_fuss_table(upper: int) -> np.ndarray:
    return np.array([sus_fuss(s) for s in range(upper)], dtype=np.int32)


def _build_dice_transition(goal: int, max_dice: int) -> np.ndarray:
    """Return ``T`` with ``T[i, N, new_s]`` = P(next state is new_s | i, N).

    Defined for ``N >= 1``. Winning outcomes (``new_s >= goal``) are absorbed:
    their probability mass is recoverable as ``1 - T[i, N, :].sum()``.
    Action ``0`` (Boar Brawl) is handled separately because it depends on ``j``.
    """
    sus = _sus_fuss_table(goal + 6 * max_dice + 1)
    T = np.zeros((goal, max_dice + 1, goal))
    for n in range(1, max_dice + 1):
        dist = distribution_as_array(n)
        for i in range(goal):
            new_scores = sus[i + np.arange(len(dist))]
            mask = new_scores < goal
            np.add.at(T[i, n], new_scores[mask], dist[mask])
    return T


def _build_boar_destination(goal: int) -> np.ndarray:
    """``D[i, j]`` is the destination state after Boar Brawl from ``(i, j)``.

    A value of ``goal`` is a sentinel meaning "immediate win."
    """
    D = np.zeros((goal, goal), dtype=np.int32)
    for i in range(goal):
        for j in range(goal):
            new_s = sus_fuss(i + boar_brawl(i, j))
            D[i, j] = new_s if new_s < goal else goal
    return D


def solve(
    goal: int = GOAL_SCORE,
    max_dice: int = MAX_DICE,
    tol: float = 1e-12,
    max_iter: int = 4000,
) -> SolverResult:
    """Compute optimal value and policy via value iteration."""
    T = _build_dice_transition(goal, max_dice)
    boar_dest = _build_boar_destination(goal)
    win_mask = boar_dest == goal
    safe_dest = np.where(win_mask, 0, boar_dest)
    j_idx = np.broadcast_to(np.arange(goal)[None, :], (goal, goal))

    V = np.zeros((goal, goal))
    Q = np.empty((goal, goal, max_dice + 1))

    iteration = 0
    for iteration in range(1, max_iter + 1):
        Vt = V.T  # V[j, new_s] -> Vt[new_s, j]
        for n in range(1, max_dice + 1):
            # Q[i, j, n] = 1 - sum_{new_s} T[i, n, new_s] * V[j, new_s]
            Q[:, :, n] = 1.0 - T[:, n, :] @ Vt
        # Action 0 — Boar Brawl
        Q[:, :, 0] = np.where(win_mask, 1.0, 1.0 - V[j_idx, safe_dest])

        V_new = Q.max(axis=2)
        diff = float(np.max(np.abs(V_new - V)))
        V = V_new
        if diff < tol:
            break

    policy = Q.argmax(axis=2).astype(np.int8)
    return SolverResult(
        values=V, policy=policy, goal=goal, max_dice=max_dice, iterations=iteration
    )


def save_solution(result: SolverResult, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        values=result.values,
        policy=result.policy,
        goal=np.int32(result.goal),
        max_dice=np.int32(result.max_dice),
        iterations=np.int32(result.iterations),
    )


def load_solution(path: str | Path) -> SolverResult:
    data = np.load(path)
    return SolverResult(
        values=data["values"],
        policy=data["policy"],
        goal=int(data["goal"]),
        max_dice=int(data["max_dice"]),
        iterations=int(data["iterations"]) if "iterations" in data.files else 0,
    )
