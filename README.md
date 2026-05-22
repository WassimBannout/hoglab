# HogLab

> A complete computational study of the **Hog** dice game — game-theoretic optimal play, a strategy-vs-strategy tournament arena, and an interactive web demo where you face the optimal AI with a live win-probability meter.

Hog is a two-player dice game from UC Berkeley's CS 61A. The standard project asks you to implement the rules and code up a "good" strategy. **HogLab goes further:** it solves the game **exactly** via value iteration over the full 100×100 state space, surfaces that policy through a clean Flask web UI, and lets you play against it with real-time analytics.

---

## Highlights

- **Provably optimal AI.** Value iteration on the (my_score, opp_score) MDP converges in ~40 sweeps to the exact win-probability surface. `V(0,0) ≈ 0.5692` is the first-mover advantage.
- **Live oracle.** Every action a human can take is annotated with its expected win probability, computed from the same value table the AI uses.
- **Tournament arena.** Round-robin between seven strategies (always-N, random, threshold, sus-fuss-aware, optimal) with 95% Wilson confidence intervals.
- **Strategy heatmaps.** Two PNGs visualizing the optimal action and win-probability across all 10,000 states.
- **63 passing tests** covering rules, distributions, solver convergence, strategies, tournament logic, and the Flask API.

---

## The Game (in one paragraph)

Two players race to 100. On your turn you choose how many dice to roll, 0 through 10. The sum is your turn score, **with three twists:**

| Rule | Effect |
| --- | --- |
| **Sow Sad** | If any die rolls a 1, your turn score is 1. |
| **Boar Brawl** | Rolling 0 dice scores `max(1, 3 · │opp_tens − my_ones│)` — strong when the opponent's tens digit is far from your ones digit. |
| **Sus Fuss** | If your new total has exactly 3 or 4 factors, it jumps to the next prime. |

These interact: Sow Sad makes rolling many dice risky, Boar Brawl rewards digit alignment, and Sus Fuss can either help you (95 → 97) or stall you (4 → 5).

---

## Quickstart

```bash
python3 -m venv .venv
.venv/bin/pip install -e .

# Solve the game and cache values
.venv/bin/hoglab solve

# Generate the two heatmaps
.venv/bin/hoglab viz

# Run a 2,000-game round robin
.venv/bin/hoglab tournament

# Play one game between two named strategies
.venv/bin/hoglab play optimal always-6

# Launch the web UI
.venv/bin/hoglab serve   # then open http://127.0.0.1:5050
```

Run the test suite with `.venv/bin/pytest`.

---

## The Solver

For each state `(i, j)` (player to move has score `i`, opponent has `j`) and each action `N ∈ {0..10}`:

```
Q(i, j, N) = Σ_k P(turn_score = k | N) · payoff(i, j, k)
```

where the payoff is `1` if `sus_fuss(i + k) ≥ 100` and `1 − V[j, sus_fuss(i + k)]` otherwise (the opponent is now the "player to move", so our win probability is the complement of theirs). The fixed point `V[i, j] = max_N Q(i, j, N)` is found by sweeping all 10,000 states 11 actions deep until `max |V_new − V| < 1e-12`. With NumPy this takes well under a second.

The dice distribution accounts for Sow Sad in closed form: given `N` dice,

```
P(turn_score = 1) = 1 − (5/6)^N
P(turn_score = k > 1) = (5/6)^N · P(sum of N iid uniform{2..6} = k)
```

where the second factor is computed by polynomial convolution.

The Boar Brawl action (`N = 0`) is **deterministic but state-dependent**, so it is handled separately during the sweep.

---

## The Web Demo

`hoglab serve` boots a Flask server that loads the solved value table and serves a single-page UI. The UI exposes:

- A board with both players' scores and a live win-probability meter (sourced from `V`, not estimated).
- Eleven action buttons (roll 0..10 dice).
- An **Ask the Oracle** button: for the current state, computes `E[win | action]` for each of the 11 actions and annotates each button with its win probability. The optimal action is highlighted in gold.
- A play log noting Sow Sad, Boar Brawl, and Sus Fuss events as they happen.

The whole frontend is hand-written HTML + CSS + JS — no build step, no framework. The CSS uses a dark theme with separate accent colors for player-vs-AI and an animated probability bar.

---

## Strategy Zoo

| Name | Description |
| --- | --- |
| `always-N` | Roll the same number of dice every turn. |
| `random` | Pick uniformly from `{0..10}`. |
| `threshold` | Take Boar Brawl if it scores ≥ `margin`, else roll `N` dice. |
| `sus-aware` | Like `threshold` but also takes Boar Brawl when Sus Fuss bumps the result above the goal. |
| `optimal` | Looks up the value-iteration policy. |

A typical tournament (2000 games per pairing, swap-sides) shows:

```
optimal beats:
  always-4    ≈ 78%   always-6 ≈ 73%   always-8 ≈ 73%
  random      ≈ 84%   threshold ≈ 64%  sus-aware ≈ 67%
```

---

## Project Layout

```
hoglab/
├── hoglab/
│   ├── engine/        rules, dice, game loop
│   ├── solver/        distribution, value iteration
│   ├── strategies/    baseline, heuristic, optimal
│   ├── tournament/    arena + Wilson intervals
│   ├── viz/           matplotlib heatmaps
│   ├── server/        Flask app + REST API
│   └── cli.py         hoglab CLI entry point
├── web/               index.html, style.css, app.js
├── tests/             pytest suite (63 tests)
└── data/              cached values + generated figures
```

---

## License

MIT.
