"""Game state tracker for PR demos."""

from dataclasses import dataclass


@dataclass
class Player:
    id: int
    name: str
    is_connected: bool = True


class GameState:
    def __init__(self):
        self.players: dict[int, Player] = {}

    def handle(self, msg):
        if msg.type == "PLAYER_ADD":
            for p in msg.data:
                self.players[p["id"]] = Player(
                    id=p["id"],
                    name=p["ign"],
                )
        elif msg.type == "PLAYER_REMOVE":
            pid = msg.data["id"]
            if pid in self.players:
                self.players[pid].is_connected = False
