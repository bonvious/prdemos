from pathlib import Path
import prdemos

FIXTURE = Path(__file__).parent / "fixtures" / "small.PRdemo"


def test_tracks_players_from_demo():
    game = prdemos.GameState(prdemos.read(FIXTURE))
    assert len(game.players) > 0
    first_player = next(iter(game.players.values()))
    assert first_player["name"]
    assert first_player["is_connected"]


def test_player_remove_sets_disconnected():
    msgs = [
        prdemos.Message(type="PLAYER_ADD", data=[{"id": 1, "ign": "TestPlayer"}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
        prdemos.Message(type="PLAYER_REMOVE", data={"id": 1}),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
    ]
    game = prdemos.GameState(msgs)
    game.next()  # process tick containing PLAYER_REMOVE
    assert game.players[1]["is_connected"] is False
    assert game.players[1]["name"] == "TestPlayer"


def test_player_update_sets_team_and_squad():
    msgs = [
        prdemos.Message(type="PLAYER_ADD", data=[{"id": 5, "ign": "Alice"}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
        prdemos.Message(type="PLAYER_UPDATE", data=[{"id": 5, "team": 2, "squad": 3}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
    ]
    game = prdemos.GameState(msgs)
    game.next()  # process tick containing PLAYER_UPDATE
    assert game.players[5]["team"] == 2
    assert game.players[5]["squad"] == 3


def test_gamestate_from_file_has_initial_state():
    game = prdemos.GameState(prdemos.read(FIXTURE))
    assert game.server is not None
    assert len(game.players) > 0


def test_gamestate_next_returns_tick():
    game = prdemos.GameState(prdemos.read(FIXTURE))
    tick = game.next()
    assert tick.number == 1
    assert len(tick.messages) > 0


def test_kill_tracked():
    msgs = [
        prdemos.Message(type="PLAYER_ADD", data=[
            {"id": 1, "ign": "Attacker"},
            {"id": 2, "ign": "Victim"},
        ]),
        prdemos.Message(type="PLAYER_UPDATE", data=[
            {"id": 1, "team": 1, "squad": 1},
            {"id": 2, "team": 2, "squad": 1},
        ]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
        prdemos.Message(type="KILL", data={"attacker": 1, "victim": 2, "weapon": "ak47"}),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
    ]
    game = prdemos.GameState(msgs)
    game.next()  # process tick containing KILL
    assert len(game.kills) == 1
    assert game.kills[0]["attacker"] == 1
    assert game.kills[0]["victim"] == 2


def test_player_update_tracks_is_alive():
    msgs = [
        prdemos.Message(type="PLAYER_ADD", data=[{"id": 1, "ign": "Bob"}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
        prdemos.Message(type="PLAYER_UPDATE", data=[{"id": 1, "is_alive": True}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
    ]
    game = prdemos.GameState(msgs)
    game.next()
    assert game.players[1]["is_alive"] is True


def test_player_update_tracks_is_alive_false():
    msgs = [
        prdemos.Message(type="PLAYER_ADD", data=[{"id": 1, "ign": "Bob"}]),
        prdemos.Message(type="PLAYER_UPDATE", data=[{"id": 1, "is_alive": True}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
        prdemos.Message(type="PLAYER_UPDATE", data=[{"id": 1, "is_alive": False}]),
        prdemos.Message(type="TICKS", data={"ticks": 1}),
    ]
    game = prdemos.GameState(msgs)
    game.next()
    assert game.players[1]["is_alive"] is False
