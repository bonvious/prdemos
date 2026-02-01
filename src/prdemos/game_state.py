"""Game state tracker for PR demos."""

from typing import TypedDict


class Player(TypedDict, total=False):
    id: int
    name: str
    team: int
    squad: int
    is_connected: bool


class GameState:
    def __init__(self):
        self.players: dict[int, Player] = {}

    def handle(self, msg):
        if msg.type == "PLAYER_ADD":
            for p in msg.data:
                self.players[p["id"]] = Player(
                    id=p["id"],
                    name=p["ign"],
                    is_connected=True,
                )
        elif msg.type == "PLAYER_UPDATE":
            for p in msg.data:
                pid = p["id"]
                if pid not in self.players:
                    continue
                player = self.players[pid]
                if "team" in p:
                    player["team"] = p["team"]
                if "squad" in p:
                    player["squad"] = p["squad"]

        elif msg.type == "PLAYER_REMOVE":
            pid = msg.data["id"]
            if pid in self.players:
                self.players[pid]["is_connected"] = False
