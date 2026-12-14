"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of `advance()` applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from prdemos._messages import (
    TICKS_UNIT_SECONDS,
    Message,
    PlayerAdd,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    Ticks,
)


@dataclass(slots=True, eq=False)
class Player:
    """A connected player, updated in place as the round goes on.

    Identity is the object itself: a reused slot or a reconnect gets a new
    `Player`, so a held reference always means the same person. The name is
    the per-round identity across objects; the hash is often missing.
    """

    id: int  # current slot; reused by others after this player leaves
    name: str  # in-game name, clan tag included; tagless names start with a space
    hash: str | None  # None when the server doesn't write it
    team: int | None = None  # 1 or 2, None until the first update
    squad: int | None = None  # 0 = no squad (commander if leader), 1-9 = squad
    is_squad_leader: bool = False  # with squad 0: the commander
    # 0-100 alive, -2 wounded, 0 gone or no soldier, -128 read error
    health: int | None = None
    vehicle_id: int | None = None  # None = on foot
    seat_number: int | None = None  # only in a vehicle
    seat_name: str | None = None  # only in a vehicle
    # The game's own counters, restored by the game when a player reconnects
    score: int | None = None
    teamwork_score: int | None = None
    kills: int | None = None
    deaths: int | None = None  # skips teamkill victims, unlike tickets


class GameState:
    """The state of a round as of the current frame.

    `advance()` walks the demo forward and applies each step's messages,
    so the state is consistent between steps. No seeking. State is added
    as consumers need it; the ticket ledger brings players, vehicles and
    flags first.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._messages = messages
        self._elapsed_ticks = 0  # sum of Ticks.ticks so far
        self.frame = 0  # number of Ticks messages seen
        self.time = 0.0  # seconds since the first message of the demo
        self._players: dict[int, Player] = {}  # slot id -> current holder

    @property
    def players(self) -> tuple[Player, ...]:
        """Players connected now."""
        return tuple(self._players.values())

    def player(self, id: int) -> Player | None:  # noqa: A002 - matches the message field name
        """Who holds slot `id` now; for resolving the current frame's messages.

        None for an id no player holds, such as a world or vehicle kill.
        """
        return self._players.get(id)

    def advance(self) -> Iterator[tuple[Message, ...]]:
        """Yield each step's messages, the closing Ticks excluded.

        When a step is yielded, the state is already updated by its
        messages and `frame` and `time` are the moment they belong to.
        The setup step comes first.
        """
        pending: list[Message] = []
        for msg in self._messages:
            if isinstance(msg, Ticks):
                yield tuple(pending)
                pending = []
                self.frame += 1
                self._elapsed_ticks += msg.ticks
                self.time = self._elapsed_ticks * TICKS_UNIT_SECONDS
            else:
                self._apply(msg)
                pending.append(msg)
        yield tuple(pending)

    def _apply(self, msg: Message) -> None:
        match msg:
            case PlayerAdd(players=records):
                for r in records:
                    self._players[r.id] = Player(
                        id=r.id, name=r.ign, hash=r.hash or None
                    )
            case PlayerRemove(id=slot):
                self._players.pop(slot, None)
            case PlayerUpdate(players=records):
                for r in records:
                    p = self._players.get(r.id)
                    if (
                        p is not None
                    ):  # an update for a slot never added has no one to go to
                        _update(p, r)
            case _:
                pass


def _update(p: Player, r: PlayerUpdateRecord) -> None:
    """Apply the fields an update carries; None means unchanged."""
    if r.team is not None:
        p.team = r.team
    if r.squad is not None:
        p.squad = r.squad
    if r.is_squad_leader is not None:
        p.is_squad_leader = r.is_squad_leader
    if r.health is not None:
        p.health = r.health
    for name in ("score", "teamwork_score", "kills", "deaths"):
        value = getattr(r, name)
        if value is not None:
            setattr(p, name, value)
    if r.vehicle is not None:
        inside = r.vehicle.id >= 0
        p.vehicle_id = r.vehicle.id if inside else None
        p.seat_number = r.vehicle.seat_number if inside else None
        p.seat_name = r.vehicle.seat_name if inside else None
