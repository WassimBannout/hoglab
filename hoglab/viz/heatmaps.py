"""Strategy and value heatmaps.

Two artifacts:
- ``optimal_action.png`` — for each ``(my, opp)`` state, the optimal number of
  dice to roll. Reveals the geometry of the policy: there's a striking
  diagonal where Boar Brawl (0 dice) becomes preferred.
- ``win_probability.png`` — for each state, the value-iteration win probability.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap

from hoglab.solver import SolverResult

_ACTION_COLORS = [
    "#7c3aed",  # 0 — Boar Brawl
    "#ec4899",  # 1
    "#f43f5e",  # 2
    "#f97316",  # 3
    "#eab308",  # 4
    "#84cc16",  # 5
    "#22c55e",  # 6
    "#06b6d4",  # 7
    "#3b82f6",  # 8
    "#6366f1",  # 9
    "#a855f7",  # 10
]


def plot_optimal_action(result: SolverResult, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 7), dpi=140)
    cmap = ListedColormap(_ACTION_COLORS[: result.max_dice + 1])
    bounds = np.arange(-0.5, result.max_dice + 1.5)
    norm = BoundaryNorm(bounds, cmap.N)

    im = ax.imshow(
        result.policy,
        origin="lower",
        cmap=cmap,
        norm=norm,
        aspect="auto",
        interpolation="nearest",
    )
    cbar = fig.colorbar(im, ax=ax, ticks=range(result.max_dice + 1))
    cbar.set_label("Optimal number of dice", fontsize=11)

    ax.set_title("Optimal Hog Strategy — # Dice to Roll", fontsize=14, pad=12)
    ax.set_xlabel("Opponent score", fontsize=11)
    ax.set_ylabel("Your score", fontsize=11)
    ax.set_xticks(range(0, result.goal + 1, 10))
    ax.set_yticks(range(0, result.goal + 1, 10))
    ax.grid(False)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_win_probability(result: SolverResult, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 7), dpi=140)
    im = ax.imshow(
        result.values,
        origin="lower",
        cmap="RdYlGn",
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="nearest",
    )
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Win probability (player to move)", fontsize=11)

    ax.set_title("Hog Win Probability — Value Iteration Fixed Point", fontsize=14, pad=12)
    ax.set_xlabel("Opponent score", fontsize=11)
    ax.set_ylabel("Your score", fontsize=11)
    ax.set_xticks(range(0, result.goal + 1, 10))
    ax.set_yticks(range(0, result.goal + 1, 10))

    # Annotate the starting state.
    ax.plot([0], [0], "o", color="black", markersize=8)
    ax.annotate(
        f"start: V(0,0) = {result.values[0, 0]:.4f}",
        xy=(0, 0),
        xytext=(15, 5),
        fontsize=10,
        color="black",
        arrowprops={"arrowstyle": "-", "color": "black", "lw": 0.8},
    )

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path
