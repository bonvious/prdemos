"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of iterating the state applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, fields
from datetime import timedelta
from enum import StrEnum, auto
from pathlib import Path
from types import MappingProxyType
from typing import Self

from prdemos._flag_table import ALWAYS_CAPTURABLE, ConfigFlag, layer_flags
from prdemos._grid import MapGrid
from prdemos._messages import (
    TICKS_UNIT_SECONDS,
    FlagList,
    FlagListRecord,
    FlagUpdate,
    FobAdd,
    FobRemove,
    MapInfo,
    Message,
    PlayerAdd,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Position,
    RallyAdd,
    RallyRemove,
    ServerDetails,
    TeamSquad,
    Ticks,
    VehicleAdd,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)
from prdemos._reader import read
from prdemos._vehicles import VehicleType, vehicle_type

_DOWN_HEALTH = -2  # the tracker writes it for a man down (damage outside 0-100)
_WRECK_HEALTH = -1  # the tracker writes it for a vehicle that is a wreck
# The area sum a team needs to make the enemy bleed (`calcTicketLossForTeam`)
_BLEED_AREA = 100


def enemy_of(team: int) -> int:
    """The other team: teams are 1 and 2."""
    return 3 - team


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleSeat:
    """The vehicle a player is in, and their seat in it."""

    id: int
    """The vehicle's id, unique within the round."""
    seat_number: int
    """A seat kind, not an index (`getPositionInVehicle`, realityvehicles.py:877): 0 the
    root object (driver or pilot), 1 a gun, cupola or UAV, 2 any other.
    """
    seat_name: str
    """The seat's template name."""


class Status(StrEnum):
    """Where a player's soldier is.

    Worked out from the tracker's alive flag and health, because neither
    says it alone: the flag is False for a down player too, and health is
    written truncated, so a soldier up below 1 HP reads 0.
    """

    UP = auto()
    """Soldier on its feet."""
    DOWN = auto()
    """Man down, can be revived."""
    DEAD = auto()
    """On the spawn screen: after a death, or not spawned yet. The tracker's default."""
    DISCONNECTED = auto()
    """Left the server."""


class _Named:
    """Fields derived from the stored ones, shared by `Player` and `PlayerSnapshot`."""

    __slots__ = ()
    name: str
    team: int
    squad: int

    @property
    def team_squad(self) -> TeamSquad | None:
        """The squad as rallies, squad names and orders name it; None out of one.

        None before the first team assignment and without a squad, the
        commander included: those messages only name squads 1-9.
        """
        if self.team == 0 or self.squad == 0:
            return None
        return TeamSquad(team=self.team, squad=self.squad)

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

    Identity is the object itself: a reconnect brings back the same `Player`, so a held
    reference always means the same person and `is` compares people. Players are keyed
    by nick, the name without the clan prefix: unique among connected players, and kept
    when a player comes back under another prefix. Read-only for consumers: `GameState`
    writes it. Keep a `snapshot()` to remember how a player was.

    A field the tracker never wrote holds the tracker's own default: 0 for team, squad,
    health and the score counters, `DEAD` for status. `GameState` clears the soldier,
    vehicle and squad of a departed player, as the game does on leaving though the
    tracker doesn't write it; team and score counters stay as last written.
    """

    id: int
    """Slot now, or the last one after leaving. Slots are reused by other players, so
    the id is not an identity: `GameState.player(id)` resolves a slot in the current
    frame's messages.
    """
    name: str
    """As written: `PREFIX nick`, or ` nick` (leading space) without a prefix."""
    hash: str | None
    """The player's hash, often missing: None when the server doesn't write it."""
    team: int = 0
    """1 or 2, 0 before the first assignment."""
    squad: int = 0
    """0 = no squad (commander if leader), 1-9 = squad."""
    is_squad_leader: bool = False
    """With squad 0: the commander."""
    status: Status = Status.DEAD
    """Where the soldier is. Trust it over `health`."""
    health: int = 0
    """As written, so trust `status` instead: 0-100 truncated (an up soldier below 1 HP
    reads 0), -2 down, 0 no soldier, -128 the game gave no value.
    """
    vehicle: Vehicle | None = None
    """The live `Vehicle` the player is in; None on foot."""
    seat_number: int | None = None
    """Set with `vehicle`; see `VehicleSeat`."""
    seat_name: str | None = None
    """Set with `vehicle`."""
    score: int = 0
    """The game's score counter, restored by the game when a player reconnects."""
    teamwork_score: int = 0
    """The game's teamwork score counter, restored on reconnect."""
    kills: int = 0
    """The game's kill counter, restored on reconnect."""
    deaths: int = 0
    """The game's death counter, restored on reconnect. Skips teamkill victims, unlike
    tickets.
    """
    position: Position | None = None
    """Where the player is, None before the tracker wrote it: the vehicle's position
    when in one (realitytracker.py:521). Written only when it moves, so up to an update
    old. A snapshot keeps it, so a moving player gets a new snapshot nearly every frame.
    """
    rotation: int | None = None
    """Camera yaw in whole degrees as written, None before the first: the vehicle
    camera's when in one (realitytracker.py:529), written only when it changes. The game
    places a FOB 5 m along the placer's yaw.
    """
    kit: str | None = None
    """The kit template the soldier wears, as written (`cf_officer`, `cf_medic_alt`):
    None before the first. Written only while up (realitytracker.py:535) and kept
    through down and death, so read it with `status`: on a dead player it is the kit
    last worn. Leaving clears it. Not `KitAllocated`, which the game fires only for
    limited kits, as requested rather than worn.
    """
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
                vehicle=self._vehicle_seat(),
                score=self.score,
                teamwork_score=self.teamwork_score,
                kills=self.kills,
                deaths=self.deaths,
                position=self.position,
                rotation=self.rotation,
                kit=self.kit,
            )
        return self._snapshot

    def _vehicle_seat(self) -> VehicleSeat | None:
        if self.vehicle is None or self.seat_number is None or self.seat_name is None:
            return None
        return VehicleSeat(
            id=self.vehicle.id, seat_number=self.seat_number, seat_name=self.seat_name
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PlayerSnapshot(_Named):
    """A player as of one moment: a value that never changes.

    Taken with `Player.snapshot()`. Holds what was true of the player then,
    so it stays true to its moment whatever the player does later. The
    fields are the `Player`'s; see there. The vehicle is its id and the
    seat, never the live `Vehicle`.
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
    """The vehicle's id and the seat, never the live `Vehicle`; None on foot."""
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0
    position: Position | None = None
    rotation: int | None = None
    kit: str | None = None


_UNSET = object()  # no value yet: a field set for the first time


@dataclass(slots=True, eq=False, kw_only=True)
class Vehicle:
    """A vehicle of the round, updated in place every frame.

    The tracker knows a vehicle only once someone has entered it, or a deployable once
    it is built (dev/facts.md): a vehicle nobody entered is not in the state, and its
    loss writes no message. Identity is the id: the tracker's counter, unique within the
    round, never reused, and what raw messages refer to. Read-only for consumers:
    `GameState` writes it.
    """

    id: int
    name: str
    """Root template name, lowercased: `us_tnk_m1a2`."""
    team: int = 0
    """1 or 2; set by the tracker's first update."""
    health: int = 0
    """As written: -1 a wreck, -128 the game gave no value."""
    last_driver: Player | None = None
    """Last player in seat 0, kept after they leave."""
    destroyed: VehicleSnapshot | None = None
    """The vehicle as of its `VehicleDestroyed` message, who was inside and their seats
    included; None while in play. Taken at the message because the frame's
    `PlayerUpdate`, written after it, already has the occupants out. The tracker also
    writes the message when it removes a vehicle without a destruction: a deployable
    taken down, or a vehicle that vanished.
    """
    vanished: bool = False
    """Gone from the engine without a destruction, as on some despawns: the tracker
    found it gone at its own update and wrote `VehicleDestroyed` after the frame's
    `PlayerUpdate`. No game event destroyed it, and the game takes no ticket for it.
    """
    _occupants: list[Player] = field(default_factory=list, repr=False)

    @property
    def type(self) -> VehicleType:
        """The game's type of the vehicle, from its template name."""
        return vehicle_type(self.name)

    @property
    def occupants(self) -> tuple[Player, ...]:
        """Players inside now, in order of getting in. Their seats are on them."""
        return tuple(self._occupants)

    def snapshot(self) -> VehicleSnapshot:
        """The vehicle as of now, frozen, occupants and last driver included."""
        return VehicleSnapshot(
            id=self.id,
            name=self.name,
            team=self.team,
            health=self.health,
            occupants=tuple(p.snapshot() for p in self._occupants),
            last_driver=self.last_driver.snapshot() if self.last_driver else None,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleSnapshot:
    """A vehicle as of one moment, with who was inside: a value that never changes.

    Taken with `Vehicle.snapshot()`. The fields are the `Vehicle`'s; see there.
    """

    id: int
    name: str
    team: int
    health: int
    occupants: tuple[PlayerSnapshot, ...]
    """Each with their seat."""
    last_driver: PlayerSnapshot | None

    @property
    def type(self) -> VehicleType:
        """The game's type of the vehicle, from its template name."""
        return vehicle_type(self.name)

    @property
    def is_wreck(self) -> bool:
        """A wreck costs no ticket when destroyed (`realitygamemode.py:213`)."""
        return self.health == _WRECK_HEALTH


@dataclass(slots=True, eq=False, kw_only=True)
class Flag:
    """A control point of the round, updated in place every frame.

    The tracker lists the flags once, at round start, and writes each neutralize and
    capture after that; flags never move. Read-only for consumers: `GameState` writes
    it.

    On a known layer (see `ConfigFlag`) a flag also carries the game's objective
    markers: `attackers`, `defender` and `bleed_target_for`. Players call a flag active
    when it has any marker, attack or defend. The markers are set when the flags are
    listed and after each owner change, as the game reruns them on every capture and
    neutralize.
    """

    id: int
    """The map's `ControlPointID`."""
    position: Position
    radius: int
    owner: int
    """0 neutral, else the team holding it."""
    last_owner: int | None = None
    """The team that held it before it last went neutral, kept through the capture that
    follows; None while it never has. The game takes tickets from it when the other team
    captures (docs/tickets.md), so a flag neutral at the start costs nothing on its
    first capture, and a flag won back by its owner costs nothing.
    """
    config: ConfigFlag | None = None
    """As the layer's config sets it; None when the layer is unknown: a custom map,
    another mode than AAS, or another game version.
    """
    attackers: frozenset[int] | None = None
    """The teams with an attack marker on it now, empty when nobody attacks it; None
    when the layer is unknown.

    An attack marker is where a team can start a take; a take under way finishes even if
    its flag loses the marker meanwhile, as the game checks only a flag at rest
    (realityflags.py:238). Both teams can hold one on a neutral flag both can take. As
    `updateObjectives` (gamemodes/cq.py:147): groups sort ascending, team 1 walks them
    upward and team 2 downward, past each group it holds whole; the next group is its
    attack group, none past the last. A team attacks the flags of that group and of
    group 99 that it does not hold, mains excepted. A layer without groups has no
    markers, group 99 included.
    """
    bleed_target_for: frozenset[int] | None = None
    """The attackers whose take of the flag would make the other team bleed
    (`isBleedFlag`, realityflags.py:105); None when the layer is unknown. The game shows
    them with its "revealed" markers, a name shared with insurgency caches.
    """

    @property
    def defender(self) -> int | None:
        """The team with a defend marker on it: the owner, when attacked.

        None for a flag nobody attacks, a neutral one, or an unknown layer.
        """
        # A team never attacks its own flag, so any attacker is the enemy
        return self.owner if self.owner and self.attackers else None


@dataclass(slots=True, eq=False, kw_only=True)
class Fob:
    """A forward outpost of the round, from its `FobAdd` to its `FobRemove`.

    Identity is the id: the engine's object id, never reused within a round (no repeat
    in 80 demos). The demo starts with every FOB standing then. It writes no builder and
    no spawns, and does not say why a FOB was removed. Read-only for consumers:
    `GameState` writes it.
    """

    id: int
    team: int
    """1 or 2."""
    position: Position
    """Never moves."""
    added: float
    """When the tracker wrote it, in seconds like `GameState.time`: on the engine
    creating it, or at the demo's start for one standing then, so an add at the start is
    not a build.
    """
    removed: float | None = None
    """When the tracker wrote its removal; None while standing."""


@dataclass(slots=True, eq=False, kw_only=True)
class Rally:
    """A squad's rally point, from its `RallyAdd` to its `RallyRemove`.

    One per squad at a time: the game deletes a squad's rally before placing its next
    (realityrally.py:658, 666). Squad 0 is the commander's rally. Unlike FOBs, a rally
    standing when the demo starts is never written: the tracker's dump of standing
    rallies fails and its removal is skipped, so such a rally is missing from the state.
    Demos that start with the round have none. Read-only for consumers: `GameState`
    writes it.
    """

    team_squad: TeamSquad
    position: Position
    """Never moves."""
    added: float
    """When the tracker wrote it, in seconds like `GameState.time`."""
    removed: float | None = None
    """When the tracker wrote its removal; None while standing."""


class GameState(Iterator[tuple[Message, ...]]):
    """The state of a round as of the current frame.

    `GameState.read(path)` reads a demo file; `GameState(messages)` takes messages
    already read, such as `parse(data)` or a filtered stream. A frame is everything
    between two `Ticks` messages.

    An iterator, not an iterable: each `next()` walks the demo one step forward, applies
    its messages and returns them, so the state is consistent between steps. Single
    pass, no seeking: a second loop continues where the first stopped, as a replay would
    apply the same messages twice. The messages a step returns are that frame's events,
    such as a `Kill` or a `FobAdd`, already applied; name the loop variable `_` when you
    don't need them.

    `Player`, `Vehicle` and `Flag` are live: updated in place, so a held one is always
    current. Their `snapshot()` keeps how one was at a moment.

    ```python
    state = prd.GameState.read("tracker.PRdemo")
    peak = 0
    for _ in state:  # step frame by frame
        peak = max(peak, len(state.players))
    print(peak, "players at most;", len(state.round_fobs), "FOBs")
    ```
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._steps = self._walk(messages)
        self._elapsed_ticks = 0  # sum of Ticks.ticks so far
        self.frame = 0
        """The current frame: the number of `Ticks` messages seen."""
        self.time = 0.0
        """Seconds since the first message of the demo."""
        self._players: dict[int, Player] = {}  # slot id -> current holder
        self._everyone: dict[str, Player] = {}  # nick -> player, departed included
        self.round_fobs: dict[int, Fob] = {}
        """Every FOB of the round by id, removed ones included: read it, don't change
        it. `fobs` is the ones standing now.
        """
        self.round_rallies: list[Rally] = []
        """Every rally of the round in order of placing, removed ones included: read it,
        don't change it. `rallies` is the ones standing now.
        """
        self._rallies: dict[TeamSquad, Rally] = {}  # standing, by squad
        self.round_vehicles: dict[int, Vehicle] = {}
        """Every vehicle of the round by id, destroyed ones included: read it, don't
        change it. `vehicles` is the ones in play now.
        """
        self._flags: dict[int, Flag] = {}  # id -> flag, in the tracker's order
        self._map: MapInfo | None = None  # from ServerDetails
        self.grid: MapGrid | None = None
        """The map grid, from `ServerDetails.map_size`; None if the demo omits the map
        size.
        """
        # The round clock's start: time limit plus briefing, from ServerDetails
        self._clock_start: float | None = None
        # The flags' configs by id; None until listed or when unknown
        self._layer: dict[int, ConfigFlag] | None = None
        self._players_updated = False  # this frame's PlayerUpdate has come
        self._bleeding_team: int | None = None  # see `bleeding_team`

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

    @property
    def vehicles(self) -> tuple[Vehicle, ...]:
        """Vehicles in play now: known to the tracker and not destroyed."""
        return tuple(v for v in self.round_vehicles.values() if v.destroyed is None)

    @property
    def fobs(self) -> tuple[Fob, ...]:
        """Fobs standing now: added and not removed."""
        return tuple(f for f in self.round_fobs.values() if f.removed is None)

    @property
    def rallies(self) -> MappingProxyType[TeamSquad, Rally]:
        """Rallies standing now, by squad: one per squad at most."""
        return MappingProxyType(self._rallies)

    @property
    def flags(self) -> tuple[Flag, ...]:
        """The round's flags, in the order the tracker listed them."""
        return tuple(self._flags.values())

    def flag(self, id: int) -> Flag | None:  # noqa: A002 - matches the message field name
        """The flag with this id; None if not listed."""
        return self._flags.get(id)

    @property
    def clock(self) -> float | None:
        """Seconds left on the round clock, as the tracker viewer shows it.

        The time limit plus the briefing, counted down from the demo's start
        (the viewer's `js/main.js:294`), so it reads the time limit as the
        briefing ends. None before `ServerDetails`. Not clamped: the round
        ends at 0, so a negative clock is bad data.
        """
        if self._clock_start is None:
            return None
        return self._clock_start - self.time

    @property
    def clock_text(self) -> str | None:
        """The round clock as the tracker viewer shows it, `4:04:59`.

        Whole seconds, rounded down like the viewer. None before `ServerDetails`.
        """
        if self.clock is None:
            return None
        return str(timedelta(seconds=int(self.clock)))

    @property
    def bleeding_team(self) -> int | None:
        """The team the flags make bleed now, 0 for none; None when unknown.

        Unknown before the flags are listed and on an unknown layer. Each team sums the
        area value its config gives it over the flags it holds; a team bleeds when the
        enemy's sum is at least 100 and larger than its own (docs/tickets.md, Ticket
        bleed), so only one team can. Ignores the game's 10-minute delay, as the state
        does not know the round's start: the ledger applies it.

        It misses two cases the demo does not show: a flag being drained back leaves
        both sums, so the game can stop a bleed before the flag falls, and a team with
        no flag and no soldier alive bleeds at the end rate, as when a capturable main
        falls.
        """
        return self._bleeding_team

    @classmethod
    def read(cls, path: str | Path) -> Self:
        """The state of the demo at `path`, before its first step."""
        return cls(read(path))

    def __next__(self) -> tuple[Message, ...]:
        """The next step's messages, the closing Ticks excluded.

        When a step is returned, the state is already updated by its
        messages and `frame` and `time` are the moment they belong to.
        The setup step comes first, so a demo always has one.
        """
        return next(self._steps)

    def _walk(self, messages: Iterable[Message]) -> Iterator[tuple[Message, ...]]:
        pending: list[Message] = []
        for msg in messages:
            if isinstance(msg, Ticks):
                yield tuple(pending)
                pending = []
                self._players_updated = False
                self.frame += 1
                self._elapsed_ticks += msg.ticks
                self.time = self._elapsed_ticks * TICKS_UNIT_SECONDS
            else:
                self._apply(msg)
                pending.append(msg)
        yield tuple(pending)

    def _apply(self, msg: Message) -> None:  # noqa: C901, PLR0912 - a flat dispatch, one arm per message type
        match msg:
            case PlayerAdd(players=records):
                for r in records:
                    self._players[r.id] = self._join(r.id, r.ign, r.hash or None)
            case PlayerRemove(id=slot):
                p = self._players.pop(slot, None)
                if p is not None:
                    _leave(p)
            case PlayerUpdate(players=records):
                self._update_players(records)
                self._players_updated = True
            case FobAdd(id=fid, team=team, position=pos):
                self._add_fob(Fob(id=fid, team=team, position=pos, added=self.time))
            case FobRemove(id=fid):
                self._remove_fob(fid)
            case RallyAdd(team_squad=ts, position=pos):
                self._add_rally(Rally(team_squad=ts, position=pos, added=self.time))
            case RallyRemove(team_squad=ts):
                self._remove_rally(ts)
            case VehicleAdd(id=vid, name=name):
                self._add_vehicle(Vehicle(id=vid, name=name.lower()))
            case VehicleUpdate(vehicles=records):
                self._update_vehicles(records)
            case VehicleDestroyed(id=vid):
                self._destroy(vid)
            case ServerDetails(
                map=info, map_size=size, round_length=limit, briefing_time=briefing
            ):
                self._map = info
                self._clock_start = limit + briefing
                self.grid = None if size is None else MapGrid(size)
            case FlagList(flags=records):
                self._list_flags(records)
            case FlagUpdate(id=fid, new_owner=owner):
                self._change_owner(fid, owner)
            case _:
                pass

    def _update_players(self, records: list[PlayerUpdateRecord]) -> None:
        for r in records:
            p = self._players.get(r.id)
            if p is None:
                continue  # a slot never added has no one to go to
            _update(p, r)
            if r.vehicle is not None:
                self._seat(p, r.vehicle)

    def _update_vehicles(self, records: list[VehicleUpdateRecord]) -> None:
        for r in records:
            v = self.round_vehicles.get(r.id)
            if v is None:
                continue  # the tracker updates only vehicles it added
            if r.team is not None:
                v.team = r.team
            if r.health is not None:
                v.health = r.health

    def _add_vehicle(self, vehicle: Vehicle) -> None:
        """Register a vehicle; a second add of its id fails loudly.

        The tracker writes each id once: for a new vehicle, or for one
        standing when the demo starts (realitytracker.py:838, 897).
        """
        if vehicle.id in self.round_vehicles:
            msg = f"vehicle {vehicle.id} added twice"
            raise ValueError(msg)
        self.round_vehicles[vehicle.id] = vehicle

    def _add_fob(self, fob: Fob) -> None:
        """Register a fob; a second add of its id fails loudly.

        The tracker writes each fob once: when the engine creates it, or
        for one standing when the demo starts (realitytracker.py:983, 1001).
        """
        if fob.id in self.round_fobs:
            msg = f"fob {fob.id} added twice"
            raise ValueError(msg)
        self.round_fobs[fob.id] = fob

    def _remove_fob(self, fid: int) -> None:
        """Mark a fob removed, kept for `fob(id)`; a stray removal fails loudly.

        The tracker writes every fob standing at the demo's start, so each
        removal has its add, and writes a removal once (realitytracker.py:991).
        """
        fob = self.round_fobs.get(fid)
        if fob is None:
            msg = f"fob {fid} removed, never added"
            raise ValueError(msg)
        if fob.removed is not None:
            msg = f"fob {fid} removed twice"
            raise ValueError(msg)
        fob.removed = self.time

    def _add_rally(self, rally: Rally) -> None:
        """Register a rally; a second one standing for its squad fails loudly.

        The game removes a squad's rally before placing its next
        (realityrally.py:658, 666), and the tracker writes both.
        """
        if rally.team_squad in self._rallies:
            msg = f"rally of {rally.team_squad} added while one stands"
            raise ValueError(msg)
        self._rallies[rally.team_squad] = rally
        self.round_rallies.append(rally)

    def _remove_rally(self, team_squad: TeamSquad) -> None:
        """Mark the squad's rally removed; a removal with none standing is skipped.

        Unlike fobs, a rally standing when the demo starts is never written:
        the tracker's dump of them indexes its two-team list with teams 1
        and 2 and fails on team 2 (realitytracker.py:1048-1055). So its
        removal may come with no add.
        """
        rally = self._rallies.pop(team_squad, None)
        if rally is not None:
            rally.removed = self.time

    def _destroy(self, vid: int) -> None:
        """Keep the vehicle as of its `VehicleDestroyed`, who was inside included.

        Events come before the frame's `PlayerUpdate`, so the occupants are
        still seated here, and out once the frame's update applies
        (dev/facts.md). One written after that update comes from
        the tracker's own update (`sendDiff`, realitytracker.py:867-877,
        1606): the vehicle vanished. A frame with no
        `PlayerUpdate` can't tell, so its removals read as destructions.
        """
        v = self.round_vehicles.get(vid)
        if v is not None and v.destroyed is None:
            v.destroyed = v.snapshot()
            v.vanished = self._players_updated

    def _list_flags(self, records: list[FlagListRecord]) -> None:
        layer = layer_flags(self._map, records) if self._map else None
        self._layer = layer
        self._flags = {
            r.id: Flag(
                id=r.id,
                position=r.position,
                radius=r.radius,
                owner=r.owner,
                config=layer[r.id] if layer else None,
            )
            for r in records
        }
        self._update_objectives()

    def _change_owner(self, fid: int, owner: int) -> None:
        f = self._flags.get(fid)
        if f is None:
            msg = f"flag {fid} changed owner, never listed"
            raise ValueError(msg)
        if owner == 0:
            f.last_owner = f.owner
        f.owner = owner
        self._update_objectives()

    def _update_objectives(self) -> None:
        """Markers and bleed, as the game sets them on a capture or neutralize.

        Markers follow `updateObjectives` (`gamemodes/cq.py:147`), bleed
        `updateTicketLoss` (`realityflags.py:132`) and `calcTicketLossForTeam`
        (`realitygamemode.py:160`). Not followed, as the demo does not show
        them: a flag being drained back leaves both sums (negative
        `takeOverChangePerSecond`, `realityflags.py:138`), and a team with no
        flag and no soldier alive bleeds at the end rate.
        """
        if self._layer is None:
            return
        flags = list(self._flags.values())
        groups: dict[int, list[Flag]] = defaultdict(list)
        for f in flags:
            config = self._layer[f.id]
            if not config.uncapturable:
                groups[config.group].append(f)
        always = groups.pop(ALWAYS_CAPTURABLE, [])
        marked: dict[int, set[int]] = {f.id: set() for f in flags}
        if groups:  # without groups the game marks none, group 99 included
            for team in (1, 2):
                group = _attack_group(groups, team)
                targets = groups[group] if group is not None else []
                for f in (*targets, *always):
                    if f.owner != team:
                        marked[f.id].add(team)
        areas = _areas(flags)
        for f in flags:
            f.attackers = frozenset(marked[f.id])
            f.bleed_target_for = frozenset(
                a for a in marked[f.id] if _take_bleeds_enemy(areas, f, a)
            )
        one, two = areas[1], areas[2]
        self._bleeding_team = 1 if _bleeds(one, two) else 2 if _bleeds(two, one) else 0

    def _seat(self, p: Player, seat: PlayerVehicle) -> None:
        """Move a player to the vehicle and seat an update writes, both sides."""
        vehicle = None
        if seat.id >= 0:  # negative: out of any vehicle
            vehicle = self.round_vehicles.get(seat.id)
            if vehicle is None:
                msg = f"{p.name!r} seated in vehicle {seat.id}, never added"
                raise ValueError(msg)
            if seat.seat_number is None or seat.seat_name is None:
                msg = f"vehicle {seat.id} without a seat: a parser bug"
                raise ValueError(msg)
        _move(p, vehicle, seat.seat_number, seat.seat_name)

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


def _attack_group(groups: dict[int, list[Flag]], team: int) -> int | None:
    """The first group along `team`'s way it does not hold whole, if any."""
    order = sorted(groups, reverse=team == 2)  # noqa: PLR2004 - team 2 walks down
    return next((g for g in order if any(f.owner != team for f in groups[g])), None)


def _areas(flags: Iterable[Flag]) -> dict[int, int]:
    """Each team's summed area value over the flags it holds."""
    areas = {1: 0, 2: 0}
    for f in flags:
        if f.owner and f.config:
            areas[f.owner] += f.config.area[f.owner - 1]
    return areas


def _bleeds(own: int, theirs: int) -> bool:
    """Whether a team bleeds, from its area sum and the enemy's."""
    return theirs >= _BLEED_AREA and theirs > own


def _take_bleeds_enemy(areas: dict[int, int], flag: Flag, attacker: int) -> bool:
    """Whether `attacker` taking `flag` would make the other team bleed.

    `areas` are the sums as the flags stand. As `isBleedFlag`
    (`realityflags.py:105`): the flag joins the attacker's sum and leaves
    the enemy's if the enemy holds it.
    """
    if flag.config is None:
        return False
    enemy = enemy_of(attacker)
    own = areas[attacker] + flag.config.area[attacker - 1]
    theirs = areas[enemy] - (flag.config.area[enemy - 1] if flag.owner == enemy else 0)
    return _bleeds(theirs, own)


def _leave(p: Player) -> None:
    """What the game does to a leaving player: soldier, kit and squad gone.

    The tracker writes nothing for a departed player, so this follows the
    game's rules instead. Team and counters stay as last written: the side
    they played for, and the score the game restores on reconnect.
    """
    p.status = Status.DISCONNECTED
    p.health = 0
    _move(p, None, None, None)
    p.squad = 0
    p.is_squad_leader = False
    p.kit = None


def _update(p: Player, r: PlayerUpdateRecord) -> None:  # noqa: C901 - flat, one if per optional field, typed
    """Apply the fields an update carries; None means unchanged.

    The vehicle is `GameState._seat`'s: it needs the vehicles.
    """
    # Status needs the alive flag and health together, so before health changes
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
    if r.score is not None:
        p.score = r.score
    if r.teamwork_score is not None:
        p.teamwork_score = r.teamwork_score
    if r.kills is not None:
        p.kills = r.kills
    if r.deaths is not None:
        p.deaths = r.deaths
    if r.position is not None:
        p.position = r.position
    if r.rotation is not None:
        p.rotation = r.rotation
    if r.kit_name is not None:
        p.kit = r.kit_name or None  # "" is the tracker's no kit yet


def _status(*, up: bool, health: int) -> Status:
    """The tracker's alive flag means up: False while down and while dead."""
    if up:
        return Status.UP
    return Status.DOWN if health == _DOWN_HEALTH else Status.DEAD


def _move(
    p: Player, vehicle: Vehicle | None, number: int | None, name: str | None
) -> None:
    """Seat a player in a vehicle, or none, keeping both sides in step."""
    if p.vehicle is not None:
        p.vehicle._occupants.remove(p)  # noqa: SLF001 - GameState writes vehicles
    p.vehicle = vehicle
    p.seat_number = number if vehicle else None
    p.seat_name = name if vehicle else None
    if vehicle is not None:
        vehicle._occupants.append(p)  # noqa: SLF001 - GameState writes vehicles
        if number == 0:
            vehicle.last_driver = p
