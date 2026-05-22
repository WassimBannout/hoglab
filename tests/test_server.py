"""Smoke tests for the Flask server API."""

from __future__ import annotations

import pytest

from hoglab.server import create_app


@pytest.fixture(scope="module")
def client():
    app = create_app()
    app.testing = True
    with app.test_client() as c:
        yield c


def _new_game(client, you_first=True):
    rv = client.post("/api/new", json={"you_first": you_first, "seed": 7})
    assert rv.status_code == 200
    return rv.get_json()


def test_new_game_returns_state(client):
    data = _new_game(client)
    assert "id" in data
    assert data["you"] == 0
    assert data["ai"] == 0
    assert data["turn"] == "you"
    assert data["goal"] == 100


def test_oracle_returns_eleven_actions(client):
    data = _new_game(client)
    rv = client.post(f"/api/oracle/{data['id']}")
    body = rv.get_json()
    assert len(body["probabilities"]) == 11
    for p in body["probabilities"]:
        assert 0.0 <= p <= 1.0
    assert 0 <= body["best_action"] <= 10


def test_roll_advances_state(client):
    data = _new_game(client)
    rv = client.post(f"/api/roll/{data['id']}", json={"num_dice": 4})
    body = rv.get_json()
    assert "events" in body
    assert len(body["events"]) >= 1
    # Either game is over or it's now player's turn (AI already played)
    assert body["finished"] or body["turn"] == "you"


def test_invalid_dice_count(client):
    data = _new_game(client)
    rv = client.post(f"/api/roll/{data['id']}", json={"num_dice": 99})
    assert rv.status_code == 400


def test_unknown_game_id(client):
    rv = client.get("/api/state/does-not-exist")
    assert rv.status_code == 404


def test_full_game_plays_to_completion(client):
    data = _new_game(client)
    game_id = data["id"]
    for _ in range(100):
        rv = client.post(f"/api/roll/{game_id}", json={"num_dice": 4})
        body = rv.get_json()
        if body.get("finished"):
            assert body["winner"] in ("you", "ai")
            return
    pytest.fail("game did not terminate")
