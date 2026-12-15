"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of `advance()` applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace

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


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleSeat:
    """The vehicle a player is in, and their seat in it."""

    id: int  # vehicle id in the current frame
    seat_number: int
    seat_name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class PlayerState:
    """A player as of one moment: a value that never changes.

    The live `Player` holds the current one and gets a new one on every
    change, so a state kept from the past stays true to its moment.
    Defaults are the tracker's own, so a field it never wrote holds its
    default. The hash is often missing.
    """

    id: int  # slot at the time; slots are reused, so not an identity
    name: str  # in-game name, clan tag included; tagless names start with a space
    hash: str | None  # None when the server doesn't write it
    team: int = 0  # 1 or 2, 0 before the first assignment
    squad: int = 0  # 0 = no squad (commander if leader), 1-9 = squad
    is_squad_leader: bool = False  # with squad 0: the commander
    # 0-100 alive, -2 wounded, 0 no soldier (dead, not spawned yet or left),
    # -128 the game gave no value
    health: int = 0
    vehicle: VehicleSeat | None = None  # None = on foot
    # The game's own counters, restored by the game when a player reconnects
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0  # skips teamkill victims, unlike tickets


@dataclass(slots=True, eq=False)
class Player:
    """A player of the round: the person, whose state changes.

    Identity is the object itself: a reconnect brings back the same
    `Player`, so a held reference always means the same person and `is`
    compares people. The name is the key: unique among connected players.
    """

    state: PlayerState  # as of the current frame

    @property
    def name(self) -> str:
        """The key: never changes for a `Player`."""
        return self.state.name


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
        self._everyone: dict[str, Player] = {}  # name -> player, departed included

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
        a new player's state before any update applies.
        """
        fresh = PlayerState(id=slot, name=name, hash=player_hash)
        p = self._everyone.get(name)
        if p is None:
            p = self._everyone[name] = Player(fresh)
        else:
            p.state = fresh
        return p


def _leave(p: Player) -> None:
    """What the game does to a leaving player: soldier and squad gone.

    The tracker writes nothing for a departed player, so this follows the
    game's rules instead. Team and counters stay as last written: the side
    they played for, and the score the game restores on reconnect.
    """
    p.state = replace(p.state, health=0, vehicle=None, squad=0, is_squad_leader=False)


def _update(p: Player, r: PlayerUpdateRecord) -> None:
    """Apply the fields an update carries; None means unchanged.

    Most records carry only fields the state doesn't hold (position, ping),
    so the state is rebuilt only when one of its own fields changed.
    """
    if (
        r.team is None
        and r.squad is None
        and r.is_squad_leader is None
        and r.health is None
        and r.vehicle is None
        and r.score is None
        and r.teamwork_score is None
        and r.kills is None
        and r.deaths is None
    ):
        return
    s = p.state
    p.state = PlayerState(
        id=s.id,
        name=s.name,
        hash=s.hash,
        team=s.team if r.team is None else r.team,
        squad=s.squad if r.squad is None else r.squad,
        is_squad_leader=(
            s.is_squad_leader if r.is_squad_leader is None else r.is_squad_leader
        ),
        health=s.health if r.health is None else r.health,
        vehicle=s.vehicle if r.vehicle is None else _vehicle_seat(r.vehicle),
        score=s.score if r.score is None else r.score,
        teamwork_score=s.teamwork_score
        if r.teamwork_score is None
        else r.teamwork_score,
        kills=s.kills if r.kills is None else r.kills,
        deaths=s.deaths if r.deaths is None else r.deaths,
    )


def _vehicle_seat(v: PlayerVehicle) -> VehicleSeat | None:
    """None for a negative id: out of any vehicle."""
    if v.id < 0:
        return None
    if v.seat_number is None or v.seat_name is None:
        msg = f"vehicle {v.id} without a seat: a parser bug"
        raise ValueError(msg)
    return VehicleSeat(id=v.id, seat_number=v.seat_number, seat_name=v.seat_name)
