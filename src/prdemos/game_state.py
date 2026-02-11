"""Game state tracker for PR demos."""

from dataclasses import dataclass, field
from typing import TypedDict

from prdemos.messages import (
    Message,
    ServerDetails, PlayersAdd, PlayersUpdate, PlayerRemove, Kill, Ticks,
)


class Player(TypedDict, total=False):
    id: int
    name: str
    team: int
    squad: int
    is_alive: bool
    is_connected: bool


class GameInfo(TypedDict, total=False):
    server_name: str
    map_name: str
    gamemode: str
    team1: str
    team2: str
    tickets1: int
    tickets2: int


@dataclass
class GameTick:
    number: int
    messages: list[Message] = field(default_factory=list)


class GameState:
    def __init__(self, messages):
        self.players: dict[int, Player] = {}
        self.game_info: GameInfo | None = None
        self.kills: list[Kill] = []
        self._msg_iter = iter(messages)
        self._tick_number = 0
        self._process_initial()

    @classmethod
    def from_file(cls, path: str) -> "GameState":
        """Create GameState from a .PRdemo file path."""
        from prdemos.reader import read
        return cls(read(path))

    @classmethod
    def from_bytes(cls, data: bytes) -> "GameState":
        """Create GameState from raw decompressed demo bytes."""
        from prdemos.parser import parse
        return cls(parse(data))

    def _process_initial(self):
        """Process messages until first TICK to build initial state."""
        for msg in self._msg_iter:
            self.handle(msg)
            if isinstance(msg, Ticks):
                self._tick_number = 1
                break

    def next(self) -> GameTick:
        """Advance one tick. Process all messages until next TICK."""
        tick = GameTick(number=self._tick_number)
        for msg in self._msg_iter:
            self.handle(msg)
            tick.messages.append(msg)
            if isinstance(msg, Ticks):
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
        if isinstance(msg, ServerDetails):
            self.game_info = GameInfo(
                server_name=msg.server_name,
                map_name=msg.map.name if msg.map else "",
                gamemode=msg.map.gamemode if msg.map else "",
                team1=msg.opfor_team,
                team2=msg.blufor_team,
                tickets1=msg.tickets1,
                tickets2=msg.tickets2,
            )

        elif isinstance(msg, PlayersAdd):
            for p in msg.players:
                self.players[p.id] = Player(
                    id=p.id,
                    name=p.ign,
                    is_connected=True,
                )

        elif isinstance(msg, PlayersUpdate):
            for p in msg.players:
                if p.id not in self.players:
                    continue
                player = self.players[p.id]
                if p.team is not None:
                    player["team"] = p.team
                if p.squad is not None:
                    player["squad"] = p.squad
                if p.is_alive is not None:
                    player["is_alive"] = p.is_alive

        elif isinstance(msg, Kill):
            self.kills.append(msg)

        elif isinstance(msg, PlayerRemove):
            if msg.id in self.players:
                self.players[msg.id]["is_connected"] = False
