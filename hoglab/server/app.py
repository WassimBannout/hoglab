"""Flask server exposing the engine + optimal AI to the web UI.

Endpoints
    GET  /                  — serve the single-page frontend.
    POST /api/new           — start a new game; returns game id + state.
    GET  /api/state/<id>    — current state.
    POST /api/oracle/<id>   — expected win probabilities for each action.
    POST /api/roll/<id>     — player rolls N dice; advances to AI turn if needed.
    POST /api/reset/<id>    — reset this game id.

State lives in memory keyed by a uuid; restart wipes everything. Fine for a
local demo and avoids needing a database.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from flask import Flask, jsonify, request, send_from_directory

from hoglab.engine.rules import (
    GOAL_SCORE,
    MAX_DICE,
    boar_brawl,
    sus_fuss,
    turn_score_from_roll,
)
from hoglab.solver import SolverResult, solve
from hoglab.solver.distribution import distribution_as_array

WEB_DIR = Path(__file__).resolve().parents[2] / "web"


@dataclass
class GameState:
    you: int = 0
    ai: int = 0
    turn: str = "you"  # "you" or "ai"
    history: list[dict] = field(default_factory=list)
    finished: bool = False
    winner: str | None = None
    you_starts: bool = True


def _ai_choose(state: GameState, solver: SolverResult) -> int:
    return int(solver.policy[state.ai, state.you])


def _win_probabilities_per_action(my: int, opp: int, solver: SolverResult) -> list[float]:
    """E[win] for the player to move (me), for each action 0..max_dice."""
    goal = solver.goal
    V = solver.values
    probs = []
    for n in range(solver.max_dice + 1):
        if n == 0:
            new_s = sus_fuss(my + boar_brawl(my, opp))
            if new_s >= goal:
                probs.append(1.0)
            else:
                probs.append(1.0 - float(V[opp, new_s]))
        else:
            dist = distribution_as_array(n)
            p_win = 0.0
            for k, p in enumerate(dist):
                if p == 0.0:
                    continue
                new_s = sus_fuss(my + int(k))
                if new_s >= goal:
                    p_win += p
                else:
                    p_win += p * (1.0 - float(V[opp, new_s]))
            probs.append(float(p_win))
    return probs


def _roll_and_score(num_dice: int, my: int, opp: int, rng: random.Random) -> tuple[int, list[int]]:
    if num_dice == 0:
        return boar_brawl(my, opp), []
    rolls = [rng.randint(1, 6) for _ in range(num_dice)]
    return turn_score_from_roll(rolls), rolls


def create_app(solver_result: SolverResult | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    games: dict[str, GameState] = {}
    rngs: dict[str, random.Random] = {}
    solver = solver_result if solver_result is not None else solve()

    @app.route("/")
    def index():
        return send_from_directory(WEB_DIR, "index.html")

    @app.route("/<path:filename>")
    def static_files(filename: str):
        return send_from_directory(WEB_DIR, filename)

    @app.post("/api/new")
    def new_game():
        body = request.get_json(silent=True) or {}
        you_first = bool(body.get("you_first", True))
        seed = int(body.get("seed", random.randrange(2**31)))
        game_id = uuid.uuid4().hex
        games[game_id] = GameState(turn="you" if you_first else "ai", you_starts=you_first)
        rngs[game_id] = random.Random(seed)
        return jsonify({"id": game_id, **_serialize(games[game_id], solver)})

    @app.get("/api/state/<game_id>")
    def get_state(game_id: str):
        state = games.get(game_id)
        if state is None:
            return jsonify({"error": "unknown game id"}), 404
        return jsonify(_serialize(state, solver))

    @app.post("/api/oracle/<game_id>")
    def oracle(game_id: str):
        state = games.get(game_id)
        if state is None:
            return jsonify({"error": "unknown game id"}), 404
        if state.finished or state.turn != "you":
            return jsonify({"probabilities": []})
        probs = _win_probabilities_per_action(state.you, state.ai, solver)
        return jsonify({
            "probabilities": probs,
            "best_action": int(np.argmax(probs)),
        })

    @app.post("/api/roll/<game_id>")
    def roll(game_id: str):
        state = games.get(game_id)
        if state is None:
            return jsonify({"error": "unknown game id"}), 404
        if state.finished:
            return jsonify({"error": "game over"}), 400
        if state.turn != "you":
            return jsonify({"error": "not your turn"}), 400
        body = request.get_json(silent=True) or {}
        num_dice = int(body.get("num_dice", 0))
        if not 0 <= num_dice <= MAX_DICE:
            return jsonify({"error": f"num_dice must be in [0, {MAX_DICE}]"}), 400

        rng = rngs[game_id]
        events = []
        # Player turn
        gained, rolls = _roll_and_score(num_dice, state.you, state.ai, rng)
        before = state.you
        state.you = sus_fuss(state.you + gained)
        events.append({
            "actor": "you",
            "num_dice": num_dice,
            "rolls": rolls,
            "gained": gained,
            "score_before": before,
            "score_after": state.you,
            "boar_brawl": num_dice == 0,
            "sow_sad": num_dice > 0 and 1 in rolls,
            "sus_fuss": state.you != before + gained,
        })
        if state.you >= GOAL_SCORE:
            state.finished = True
            state.winner = "you"
            state.history.extend(events)
            return jsonify({"events": events, **_serialize(state, solver)})
        state.turn = "ai"

        # AI plays until it becomes player's turn again or game ends
        while state.turn == "ai" and not state.finished:
            ai_dice = _ai_choose(state, solver)
            gained, rolls = _roll_and_score(ai_dice, state.ai, state.you, rng)
            before = state.ai
            state.ai = sus_fuss(state.ai + gained)
            events.append({
                "actor": "ai",
                "num_dice": ai_dice,
                "rolls": rolls,
                "gained": gained,
                "score_before": before,
                "score_after": state.ai,
                "boar_brawl": ai_dice == 0,
                "sow_sad": ai_dice > 0 and 1 in rolls,
                "sus_fuss": state.ai != before + gained,
            })
            if state.ai >= GOAL_SCORE:
                state.finished = True
                state.winner = "ai"
                break
            state.turn = "you"

        state.history.extend(events)
        return jsonify({"events": events, **_serialize(state, solver)})

    @app.post("/api/reset/<game_id>")
    def reset(game_id: str):
        body = request.get_json(silent=True) or {}
        you_first = bool(body.get("you_first", True))
        seed = int(body.get("seed", random.randrange(2**31)))
        games[game_id] = GameState(turn="you" if you_first else "ai", you_starts=you_first)
        rngs[game_id] = random.Random(seed)
        return jsonify(_serialize(games[game_id], solver))

    return app


def _serialize(state: GameState, solver: SolverResult) -> dict:
    win_prob = None
    if not state.finished:
        if state.turn == "you":
            win_prob = float(solver.values[state.you, state.ai])
        else:
            win_prob = 1.0 - float(solver.values[state.ai, state.you])
    return {
        "you": state.you,
        "ai": state.ai,
        "turn": state.turn,
        "finished": state.finished,
        "winner": state.winner,
        "win_probability_you": win_prob,
        "history": state.history,
        "goal": GOAL_SCORE,
        "max_dice": MAX_DICE,
    }
