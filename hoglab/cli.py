"""HogLab command-line interface."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from hoglab.engine import play, make_fair_dice
from hoglab.solver import load_solution, save_solution, solve
from hoglab.strategies import (
    AlwaysRoll,
    OptimalStrategy,
    RandomStrategy,
    SusFussAwareStrategy,
    ThresholdStrategy,
)
from hoglab.tournament import round_robin
from hoglab.viz import plot_optimal_action, plot_win_probability

console = Console()

DEFAULT_VALUES_PATH = Path("data/values.npz")


def _load_or_solve(path: Path):
    if path.exists():
        return load_solution(path)
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as p:
        p.add_task("Solving Hog via value iteration…", total=None)
        result = solve()
    save_solution(result, path)
    return result


def cmd_solve(args: argparse.Namespace) -> int:
    path = Path(args.out)
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as p:
        p.add_task("Solving Hog via value iteration…", total=None)
        result = solve()
    save_solution(result, path)
    console.print(
        Panel.fit(
            f"[bold green]Solved.[/]\n"
            f"V(0,0) = [bold]{result.values[0,0]:.6f}[/]\n"
            f"Iterations: {result.iterations}\n"
            f"Saved to: {path}",
            title="Hog · Value Iteration",
        )
    )
    return 0


def cmd_viz(args: argparse.Namespace) -> int:
    result = _load_or_solve(Path(args.values))
    fig_dir = Path(args.figures)
    p1 = plot_optimal_action(result, fig_dir / "optimal_action.png")
    p2 = plot_win_probability(result, fig_dir / "win_probability.png")
    console.print(f"[green]Wrote[/] {p1}\n[green]Wrote[/] {p2}")
    return 0


def cmd_tournament(args: argparse.Namespace) -> int:
    result = _load_or_solve(Path(args.values))
    strategies = [
        AlwaysRoll(4),
        AlwaysRoll(6),
        AlwaysRoll(8),
        RandomStrategy(seed=0),
        ThresholdStrategy(margin=8, num_rolls=6),
        SusFussAwareStrategy(margin=8, num_rolls=6),
        OptimalStrategy(result),
    ]
    n = args.games
    with Progress(SpinnerColumn(), TextColumn("{task.description}"), transient=True) as p:
        p.add_task(f"Running {n}-game round robin…", total=None)
        matches = round_robin(strategies, games=n)

    table = Table(title=f"Round robin · {n} games per pairing (Wilson 95% CI)")
    table.add_column("Player 0", style="cyan")
    table.add_column("Player 1", style="magenta")
    table.add_column("Win rate (P0)", justify="right")
    table.add_column("95% CI", justify="right")
    table.add_column("Avg turns", justify="right")

    csv_rows = [
        ("strategy0", "strategy1", "games", "wins0", "wins1", "win_rate0", "ci_low", "ci_high", "avg_turns")
    ]
    for m in matches:
        lo, hi = m.wilson_ci
        table.add_row(
            m.strategy0,
            m.strategy1,
            f"{m.win_rate0:.3f}",
            f"[{lo:.3f}, {hi:.3f}]",
            f"{m.avg_turns:.1f}",
        )
        csv_rows.append(
            (m.strategy0, m.strategy1, m.games, m.wins0, m.wins1, m.win_rate0, lo, hi, m.avg_turns)
        )
    console.print(table)

    if args.csv:
        Path(args.csv).parent.mkdir(parents=True, exist_ok=True)
        with open(args.csv, "w", newline="") as f:
            csv.writer(f).writerows(csv_rows)
        console.print(f"[green]Wrote[/] {args.csv}")
    return 0


def cmd_play(args: argparse.Namespace) -> int:
    """Play one game in the terminal between two named strategies."""
    result = _load_or_solve(Path(args.values))
    strategies = {
        "optimal": OptimalStrategy(result),
        "random": RandomStrategy(),
        "always-4": AlwaysRoll(4),
        "always-5": AlwaysRoll(5),
        "always-6": AlwaysRoll(6),
        "threshold": ThresholdStrategy(),
        "sus-aware": SusFussAwareStrategy(),
    }
    s0 = strategies[args.player0]
    s1 = strategies[args.player1]
    res = play(s0, s1, dice=make_fair_dice(seed=args.seed))
    panel = Panel.fit(
        f"[cyan]{s0.name}[/] {res.score0}  vs  {res.score1} [magenta]{s1.name}[/]\n"
        f"Turns: {res.turns}\n"
        f"Winner: [bold]{s0.name if res.winner == 0 else s1.name}[/]",
        title="Hog · Single Game",
    )
    console.print(panel)
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from hoglab.server import create_app

    result = _load_or_solve(Path(args.values))
    app = create_app(solver_result=result)
    console.print(
        Panel.fit(
            f"Serving HogLab on [bold]http://{args.host}:{args.port}[/]\n"
            f"V(0,0) = {result.values[0,0]:.6f}",
            title="HogLab · Server",
        )
    )
    app.run(host=args.host, port=args.port, debug=args.debug)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hoglab", description="HogLab — game-theoretic Hog.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("solve", help="Run value iteration and cache to disk")
    p.add_argument("--out", default=str(DEFAULT_VALUES_PATH))
    p.set_defaults(func=cmd_solve)

    p = sub.add_parser("viz", help="Generate strategy + value heatmaps")
    p.add_argument("--values", default=str(DEFAULT_VALUES_PATH))
    p.add_argument("--figures", default="data/figures")
    p.set_defaults(func=cmd_viz)

    p = sub.add_parser("tournament", help="Round robin between strategies")
    p.add_argument("--values", default=str(DEFAULT_VALUES_PATH))
    p.add_argument("--games", type=int, default=2000)
    p.add_argument("--csv", default="data/tournament.csv")
    p.set_defaults(func=cmd_tournament)

    p = sub.add_parser("play", help="Play one game between two strategies")
    p.add_argument("player0")
    p.add_argument("player1")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--values", default=str(DEFAULT_VALUES_PATH))
    p.set_defaults(func=cmd_play)

    p = sub.add_parser("serve", help="Launch the Flask web demo")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5050)
    p.add_argument("--debug", action="store_true")
    p.add_argument("--values", default=str(DEFAULT_VALUES_PATH))
    p.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
