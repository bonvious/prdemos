"""Game state tracker for PR demos."""

from dataclasses import dataclass, field
from typing import TypedDict
from prdemos.reader import read, Message


class Player(TypedDict, total=False):
    id: int
    name: str
    team: int
    squad: int
    is_connected: bool


class ServerInfo(TypedDict, total=False):
    server_name: str
    map_name: str
    gamemode: str
    team1: str
    team2: str
    tickets1: int
    tickets2: int


@dataclass
class Tick:
    number: int
    messages: list[Message] = field(default_factory=list)


class GameState:
    def __init__(self, path=None):
        self.players: dict[int, Player] = {}
        self.server: ServerInfo | None = None
        self._messages = None
        self._msg_iter = None
        self._tick_number = 0

        if path is not None:
            self._messages = read(path)
            self._msg_iter = iter(self._messages)
            self._process_initial()

    def _process_initial(self):
        """Process messages until first TICK to build initial state."""
        for msg in self._msg_iter:
            self.handle(msg)
            if msg.type == "TICKS":
                self._tick_number = 1
                break

    def next(self) -> Tick:
        """Advance one tick. Process all messages until next TICK."""
        if self._msg_iter is None:
            raise StopIteration

        tick = Tick(number=self._tick_number)
        for msg in self._msg_iter:
            self.handle(msg)
            tick.messages.append(msg)
            if msg.type == "TICKS":
                self._tick_number += 1
                break
        else:
            if not tick.messages:
                raise StopIteration

        return tick

    def __iter__(self):
        return self

    def __next__(self):
        return self.next()

    def handle(self, msg):
        if msg.type == "SERVER_DETAILS":
            self.server = ServerInfo(
                server_name=msg.data.get("server_name", ""),
                map_name=msg.data.get("map", {}).get("name", ""),
                gamemode=msg.data.get("map", {}).get("gamemode", ""),
                team1=msg.data.get("blufor_team", ""),
                team2=msg.data.get("opfor_team", ""),
                tickets1=msg.data.get("tickets1", 0),
                tickets2=msg.data.get("tickets2", 0),
            )

        elif msg.type == "PLAYER_ADD":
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
