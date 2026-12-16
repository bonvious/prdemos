"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of `advance()` applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, fields
from enum import StrEnum, auto

from prdemos._flag_table import ALWAYS_CAPTURABLE, ConfigFlag, layer_flags
from prdemos._messages import (
    TICKS_UNIT_SECONDS,
    FlagList,
    FlagListRecord,
    FlagUpdate,
    MapInfo,
    Message,
    PlayerAdd,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Position,
    ServerDetails,
    Ticks,
    VehicleAdd,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)
from prdemos._vehicles import VehicleType, vehicle_type

_DOWN_HEALTH = -2  # the tracker writes it for a man down (damage outside 0-100)
_WRECK_HEALTH = -1  # the tracker writes it for a vehicle that is a wreck
# The area sum a team needs to make the enemy bleed (`calcTicketLossForTeam`)
_BLEED_AREA = 100


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleSeat:
    """The vehicle a player is in, and their seat in it."""

    id: int  # the vehicle's id, unique within the round
    # A seat kind, not an index (`getPositionInVehicle`, realityvehicles.py:877):
    # 0 the root object (driver or pilot), 1 a gun, cupola or UAV, 2 any other
    seat_number: int
    seat_name: str  # the seat's template name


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
    vehicle: Vehicle | None = None  # None = on foot
    seat_number: int | None = None  # set with `vehicle`; see `VehicleSeat`
    seat_name: str | None = None  # set with `vehicle`
    # The game's own counters, restored by the game when a player reconnects
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0  # skips teamkill victims, unlike tickets
    # The vehicle's, when in one (realitytracker.py:521); written only when
    # it moves, so up to an update old
    position: Position | None = None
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
    score: int = 0
    teamwork_score: int = 0
    kills: int = 0
    deaths: int = 0
    position: Position | None = None


_UNSET = object()  # no value yet: a field set for the first time


@dataclass(slots=True, eq=False, kw_only=True)
class Vehicle:
    """A vehicle of the round, updated in place every frame.

    The tracker knows a vehicle only once someone has entered it, or a
    deployable once it is built (docs/internals/facts.md). Identity is the
    id: the tracker's counter, unique within the round and never reused.
    Read-only for consumers: `GameState` writes it.
    """

    id: int
    name: str  # root template name, lowercased: `us_tnk_m1a2`
    team: int = 0  # 1 or 2; set by the tracker's first update
    health: int = 0  # as written: -1 a wreck, -128 the game gave no value
    last_driver: Player | None = None  # last player in seat 0, kept after they leave
    # The vehicle as of its `VehicleDestroyed` message, who was inside included;
    # None while in play. The tracker also writes the message when a vehicle
    # is removed without being destroyed, such as a deployable taken down
    destroyed: VehicleSnapshot | None = None
    # Gone from the engine without a destruction, as on some despawns: the
    # tracker noticed at its update and wrote `VehicleDestroyed` then, after
    # the frame's `PlayerUpdate` (`sendDiff`, realitytracker.py:867-877, 1606).
    # The game takes no ticket for it
    vanished: bool = False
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
        """The vehicle as of now, frozen, with who is inside."""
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
    occupants: tuple[PlayerSnapshot, ...]  # each with their seat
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

    The tracker lists the flags once, at round start, and writes each
    neutralize and capture after that. Read-only for consumers: `GameState`
    writes it.
    """

    id: int  # the map's ControlPointID
    position: Position
    radius: int
    owner: int  # 0 neutral, else the team holding it
    # Who held it before it last went neutral; the game charges them when
    # the other team captures (docs/tickets.md)
    last_owner: int | None = None
    # As the layer's config sets it; None when the layer is unknown: a
    # custom map, another mode than AAS, or another game version
    config: ConfigFlag | None = None
    # The teams with an attack marker on it now: both on a neutral flag
    # both can take. None when the layer is unknown. See `GameState`,
    # Markers
    attackers: frozenset[int] | None = None
    # The attackers it is a bleed flag for: their take would make the other
    # team bleed (`isBleedFlag`, realityflags.py:105). The game shows it with
    # the markers it calls revealed, a name shared with insurgency caches.
    # None when the layer is unknown
    bleed_flag_for: frozenset[int] | None = None

    @property
    def defender(self) -> int | None:
        """The team with a defend marker on it: the owner, when attacked.

        None for a flag nobody attacks, a neutral one, or an unknown layer.
        A team never attacks its own flag, so any attacker is the enemy.
        """
        return self.owner if self.owner and self.attackers else None


class GameState:
    """The state of a round as of the current frame.

    `advance()` walks the demo forward and applies each step's messages,
    so the state is consistent between steps. No seeking. State is added
    as consumers need it; the ticket ledger brings players, vehicles and
    flags first.

    Markers: on a known AAS layer, each flag's `attackers` follow
    `updateObjectives` (`gamemodes/cq.py:147`), which the game runs on every
    capture and neutralize, so they are set when the flags are listed and
    after each owner change. The groups sort ascending; team 1 walks them
    upward, team 2 downward, past each group it holds whole. The next group
    is its attack group, none past the last. A team attacks the flags of
    that group and of group 99 that it does not hold, mains excepted.

    An attack marker is where a team can start a take. One under way
    finishes even if its flag loses the marker meanwhile, as when the enemy
    recaps the group behind it: the game checks only a flag at rest
    (`updateCapture`, `realityflags.py:238`), and the demo does not show how
    far a flag has moved.

    Bleed: on a known AAS layer, `bleeding_team` follows `updateTicketLoss`
    (`realityflags.py:132`) and `calcTicketLossForTeam`
    (`realitygamemode.py:160`). Each team sums the `areaValue` its config
    gives it over the flags it holds; a team bleeds when the enemy's sum is
    at least 100 and larger than its own. A flag's area values are per team,
    so the last flag before a main is often worth 1000 to the enemy alone:
    taking it makes the team bleed at once. Mains are worth 0. Not modeled:
    a flag being drained back leaves both sums (its `takeOverChangePerSecond`
    is negative, `realityflags.py:138`), so the game stops the bleed before
    the flag falls, and the demo does not show the drain; and the end loss
    of a team with no flag and no soldier alive, as when a capturable main
    falls.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._messages = messages
        self._elapsed_ticks = 0  # sum of Ticks.ticks so far
        self.frame = 0  # number of Ticks messages seen
        self.time = 0.0  # seconds since the first message of the demo
        self._players: dict[int, Player] = {}  # slot id -> current holder
        self._everyone: dict[str, Player] = {}  # nick -> player, departed included
        self._vehicles: dict[int, Vehicle] = {}  # id -> vehicle, destroyed included
        self._flags: dict[int, Flag] = {}  # id -> flag, in the tracker's order
        self._map: MapInfo | None = None  # from ServerDetails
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
        return tuple(v for v in self._vehicles.values() if v.destroyed is None)

    def vehicle(self, id: int) -> Vehicle | None:  # noqa: A002 - matches the message field name
        """The vehicle with this id, destroyed ones included; None if never seen."""
        return self._vehicles.get(id)

    @property
    def flags(self) -> tuple[Flag, ...]:
        """The round's flags, in the order the tracker listed them."""
        return tuple(self._flags.values())

    def flag(self, id: int) -> Flag | None:  # noqa: A002 - matches the message field name
        """The flag with this id; None if not listed."""
        return self._flags.get(id)

    @property
    def bleeding_team(self) -> int | None:
        """The team the flags make bleed now, 0 for none; None when unknown.

        Unknown before the flags are listed and on an unknown layer. The game
        takes no bleed tickets in the round's first 10 minutes, except on
        old bleed system layers; that is the ledger's, as the state does not
        know the round's start. See the class docstring, Bleed.
        """
        return self._bleeding_team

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
                self._players_updated = False
                self.frame += 1
                self._elapsed_ticks += msg.ticks
                self.time = self._elapsed_ticks * TICKS_UNIT_SECONDS
            else:
                self._apply(msg)
                pending.append(msg)
        yield tuple(pending)

    def _apply(self, msg: Message) -> None:  # noqa: C901 - a flat dispatch, one arm per message type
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
            case VehicleAdd(id=vid, name=name):
                self._vehicles.setdefault(vid, Vehicle(id=vid, name=name.lower()))
            case VehicleUpdate(vehicles=records):
                self._update_vehicles(records)
            case VehicleDestroyed(id=vid):
                self._destroy(vid)
            case ServerDetails(map=info):
                self._map = info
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
            v = self._vehicles.get(r.id)
            if v is None:
                continue  # the tracker updates only vehicles it added
            if r.team is not None:
                v.team = r.team
            if r.health is not None:
                v.health = r.health

    def _destroy(self, vid: int) -> None:
        """Keep the vehicle as of its `VehicleDestroyed`, who was inside included.

        Events come before the frame's `PlayerUpdate`, so the occupants are
        still seated here, and out once the frame's update applies
        (docs/internals/facts.md). One written after that update comes from
        the tracker's own update: the vehicle vanished. A frame with no
        `PlayerUpdate` can't tell, so its removals read as destructions.
        """
        v = self._vehicles.get(vid)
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

        See the class docstring, Markers and Bleed.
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
        for f in flags:
            f.attackers = frozenset(marked[f.id])
            f.bleed_flag_for = frozenset(
                a for a in marked[f.id] if _takes_bleed(flags, f, a)
            )
        self._bleeding_team = _bleeder(_areas(flags))

    def _seat(self, p: Player, seat: PlayerVehicle) -> None:
        """Move a player to the vehicle and seat an update writes, both sides."""
        vehicle = None
        if seat.id >= 0:  # negative: out of any vehicle
            vehicle = self._vehicles.get(seat.id)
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


def _bleeder(areas: dict[int, int]) -> int:
    """The team the area sums make bleed, 0 for none.

    Only one team can: the enemy's sum must be larger than its own.
    """
    for team, enemy in ((1, 2), (2, 1)):
        if areas[enemy] >= _BLEED_AREA and areas[enemy] > areas[team]:
            return team
    return 0


def _takes_bleed(flags: list[Flag], flag: Flag, attacker: int) -> bool:
    """Whether `attacker` taking `flag` would make the other team bleed.

    As `isBleedFlag` (`realityflags.py:105`): the flag counts for the
    attacker, whoever holds it now, and the other flags as they stand.
    """
    areas = _areas(f for f in flags if f is not flag)
    if flag.config:
        areas[attacker] += flag.config.area[attacker - 1]
    return _bleeder(areas) == 3 - attacker


def _leave(p: Player) -> None:
    """What the game does to a leaving player: soldier and squad gone.

    The tracker writes nothing for a departed player, so this follows the
    game's rules instead. Team and counters stay as last written: the side
    they played for, and the score the game restores on reconnect.
    """
    p.status = Status.DISCONNECTED
    p.health = 0
    _move(p, None, None, None)
    p.squad = 0
    p.is_squad_leader = False


def _update(p: Player, r: PlayerUpdateRecord) -> None:
    """Apply the fields an update carries; None means unchanged.

    Most records carry only the position, or fields the player doesn't hold (ping).
    Status comes from the alive flag and health together, so it is worked
    out before health changes. The vehicle is `GameState._seat`'s: it needs
    the vehicles.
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
