from pathlib import Path
import prdemos

FIXTURE = Path(__file__).parent / "fixtures" / "small.PRdemo"


def test_tracks_players_from_demo():
    gs = prdemos.GameState()
    for msg in prdemos.read(FIXTURE):
        gs.handle(msg)
    assert len(gs.players) > 0
    first_player = next(iter(gs.players.values()))
    assert first_player["name"]
    assert first_player["is_connected"]


def test_player_remove_sets_disconnected():
    gs = prdemos.GameState()
    gs.handle(prdemos.Message(type="PLAYER_ADD", data=[{"id": 1, "ign": "TestPlayer"}]))
    gs.handle(prdemos.Message(type="PLAYER_REMOVE", data={"id": 1}))
    assert gs.players[1]["is_connected"] is False
    assert gs.players[1]["name"] == "TestPlayer"


def test_player_update_sets_team_and_squad():
    gs = prdemos.GameState()
    gs.handle(prdemos.Message(type="PLAYER_ADD", data=[{"id": 5, "ign": "Alice"}]))
    gs.handle(prdemos.Message(type="PLAYER_UPDATE", data=[{"id": 5, "team": 2, "squad": 3}]))
    assert gs.players[5]["team"] == 2
    assert gs.players[5]["squad"] == 3


def test_gamestate_from_file_has_initial_state():
    game = prdemos.GameState(FIXTURE)
    assert game.server is not None
    assert len(game.players) > 0


def test_gamestate_next_returns_tick():
    game = prdemos.GameState(FIXTURE)
    tick = game.next()
    assert tick.number == 1
    assert len(tick.messages) > 0
