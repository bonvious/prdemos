"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of `advance()` applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, fields
from enum import StrEnum, auto

from prdemos._messages import (
    TICKS_UNIT_SECONDS,
    Message,
    PlayerAdd,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Ticks,
)

_DOWN_HEALTH = -2  # the tracker writes it for a man down (damage outside 0-100)


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleSeat:
    """The vehicle a player is in, and their seat in it."""

    id: int  # vehicle id in the current frame
    seat_number: int
    seat_name: str


class Status(StrEnum):
    """Where a player's soldier is.

    Worked out from the tracker's alive flag and health, because neither
    says it alone: the flag is False for a down player too, and health is
    written truncated, so a soldier up below 1 HP reads 0.
    """

    UP = auto()  # soldier on its feet
    DOWN = auto()  # man down, can be revived
    DEAD = auto()  # spawn screen: after a death, or not spawned yet
    DISCONNECTED = auto()


class _Named:
    """Prefix and nick from `name`, shared by `Player` and `PlayerSnapshot`."""

    __slots__ = ()
    name: str

    @property
    def prefix(self) -> str:
        """Clan prefix, "" without one. Chosen in launcher; can change on reconnect."""
        prefix, _, _ = self.name.rpartition(" ")
        return prefix

    @property
    def nick(self) -> str:
        """The account name: the name without the prefix. Never changes."""
        _, _, nick = self.name.rpartition(" ")
        return nick


@dataclass(slots=True, eq=False, kw_only=True)
class Player(_Named):
    """A player of the round: the person, updated in place every frame.

    Identity is the object itself: a reconnect brings back the same
    `Player`, so a held reference always means the same person and `is`
    compares people. The nick is the key: unique among connected players,
    and kept when the prefix changes. Read-only for consumers: `GameState`
    writes it. Keep a `snapshot()` to remember how a player was.

    Defaults are the tracker's own, so a field it never wrote holds its
    default. The hash is often missing.
    """

    id: int  # slot now, or the last one after leaving; reused, so not an identity
    name: str  # as written: `PREFIX nick`, or ` nick` (leading space) without a prefix
    hash: str | None  # None when the server doesn't write it
    team: int = 0  # 1 or 2, 0 before the first assignment
    squad: int = 0  # 0 = no squad (commander if leader), 1-9 = squad
    is_squad_leader: bool = False  # with squad 0: the commander
    status: Status = Status.DEAD  # the tracker's default: not alive, no soldier
    # As written, so trust `status` instead: 0-100 truncated (an up soldier
    # below 1 HP reads 0), -2 down, 0 no soldier, -128 the game gave no value
    health: int = 0
    vehicle: VehicleSeat | None = None  # None = on foot
    # The game's own counters, restored by the game when a player reconnects
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0  # skips teamkill victims, unlike tickets
    # The last snapshot, until a field changes
    _snapshot: PlayerSnapshot | None = field(default=None, init=False, repr=False)

    def __setattr__(self, name: str, value: object) -> None:
        """Drop the cached snapshot when a field really changes."""
        if name != "_snapshot" and getattr(self, name, _UNSET) != value:
            object.__setattr__(self, "_snapshot", None)
        object.__setattr__(self, name, value)

    def snapshot(self) -> PlayerSnapshot:
        """The player as of now, frozen. The same object until a field changes."""
        if self._snapshot is None:
            self._snapshot = PlayerSnapshot(
                id=self.id,
                name=self.name,
                hash=self.hash,
                team=self.team,
                squad=self.squad,
                is_squad_leader=self.is_squad_leader,
                status=self.status,
                health=self.health,
                vehicle=self.vehicle,
                score=self.score,
                teamwork_score=self.teamwork_score,
                kills=self.kills,
                deaths=self.deaths,
            )
        return self._snapshot


@dataclass(frozen=True, slots=True, kw_only=True)
class PlayerSnapshot(_Named):
    """A player as of one moment: a value that never changes.

    Taken with `Player.snapshot()`. Holds what was true of the player then,
    so it stays true to its moment whatever the player does later. The
    fields are the `Player`'s; see there.
    """

    id: int
    name: str
    hash: str | None
    team: int = 0
    squad: int = 0
    is_squad_leader: bool = False
    status: Status = Status.DEAD
    health: int = 0
    vehicle: VehicleSeat | None = None
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0


_UNSET = object()  # no value yet: a field set for the first time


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
        self._everyone: dict[str, Player] = {}  # nick -> player, departed included

    @property
    def players(self) -> tuple[Player, ...]:
        """Players connected now."""
        return tuple(self._players.values())

    @property
    def everyone(self) -> tuple[Player, ...]:
        """Everyone who connected this round, departed players included.

        In order of first connect. Departed players are those not in
        `players`.
        """
        return tuple(self._everyone.values())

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
                    self._players[r.id] = self._join(r.id, r.ign, r.hash or None)
            case PlayerRemove(id=slot):
                p = self._players.pop(slot, None)
                if p is not None:
                    _leave(p)
            case PlayerUpdate(players=records):
                for r in records:
                    p = self._players.get(r.id)
                    if (
                        p is not None
                    ):  # an update for a slot never added has no one to go to
                        _update(p, r)
            case _:
                pass

    def _join(self, slot: int, name: str, player_hash: str | None) -> Player:
        """A new player, or the same `Player` back from a reconnect.

        The tracker writes a reconnected player's first update as a diff
        against its fresh defaults, so the returning player is reset to
        a new player's fields before any update applies.
        """
        fresh = Player(id=slot, name=name, hash=player_hash)
        p = self._everyone.get(fresh.nick)
        if p is None:
            p = self._everyone[fresh.nick] = fresh
        elif any(q is p for q in self._players.values()):
            msg = f"{name!r} joined while {p.name!r} is connected: same nick"
            raise ValueError(msg)
        else:
            for f in fields(Player):
                if f.init:
                    setattr(p, f.name, getattr(fresh, f.name))
        return p


def _leave(p: Player) -> None:
    """What the game does to a leaving player: soldier and squad gone.

    The tracker writes nothing for a departed player, so this follows the
    game's rules instead. Team and counters stay as last written: the side
    they played for, and the score the game restores on reconnect.
    """
    p.status = Status.DISCONNECTED
    p.health = 0
    p.vehicle = None
    p.squad = 0
    p.is_squad_leader = False


def _update(p: Player, r: PlayerUpdateRecord) -> None:
    """Apply the fields an update carries; None means unchanged.

    Most records carry only fields the player doesn't hold (position, ping).
    Status comes from the alive flag and health together, so it is worked
    out before health changes.
    """
    if r.is_alive is not None or r.health is not None:
        up = p.status is Status.UP if r.is_alive is None else r.is_alive
        health = p.health if r.health is None else r.health
        p.status = _status(up=up, health=health)
        p.health = health
    if r.team is not None:
        p.team = r.team
    if r.squad is not None:
        p.squad = r.squad
    if r.is_squad_leader is not None:
        p.is_squad_leader = r.is_squad_leader
    if r.vehicle is not None:
        p.vehicle = _vehicle_seat(r.vehicle)
    if r.score is not None:
        p.score = r.score
    if r.teamwork_score is not None:
        p.teamwork_score = r.teamwork_score
    if r.kills is not None:
        p.kills = r.kills
    if r.deaths is not None:
        p.deaths = r.deaths


def _status(*, up: bool, health: int) -> Status:
    """The tracker's alive flag means up: False while down and while dead."""
    if up:
        return Status.UP
    return Status.DOWN if health == _DOWN_HEALTH else Status.DEAD


def _vehicle_seat(v: PlayerVehicle) -> VehicleSeat | None:
    """None for a negative id: out of any vehicle."""
    if v.id < 0:
        return None
    if v.seat_number is None or v.seat_name is None:
        msg = f"vehicle {v.id} without a seat: a parser bug"
        raise ValueError(msg)
    return VehicleSeat(id=v.id, seat_number=v.seat_number, seat_name=v.seat_name)
