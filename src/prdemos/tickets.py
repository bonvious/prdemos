"""Ticket ledger: every ticket change of a round, and what caused it.

`ledger(demo)` reads a whole round and returns a frozen `Ledger`: its `entries`, one per
ticket change with its cause, and `uncharged`, the losses no ticket charged. Facts only:
summing and choosing who gets credit is up to the caller.

The game takes a ticket when a soldier goes down and another when they die for good, a
vehicle's `ticket_cost` when it is destroyed, and a flag's capture cost when the enemy
takes it after neutralizing it; bleed drains on top. The attacker never matters. No
ticket is taken in the 5 s between a team's zero and `RoundEnd`.

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    match entry.cause:
        case tickets.Down(victim=v, attacker=a, weapon=w):
            print(entry.time, v.nick, "down by", a.nick if a else "?", w)
        case tickets.FlagLoss(flag=f, capturing_team=t):
            print(entry.time, "flag", f, "taken by team", t)
        case tickets.Unexplained(candidates=c):
            print(entry.time, entry.delta, [p.nick for p in c])
```

How a ticket is traced:

- Each `Tickets` message yields entries that add up to its delta, bleed folded in
  included.
- A ticket right after a `Kill` or a `VehicleDestroyed`, or right before a capture's
  `FlagUpdate`, is that loss.
- A soldier's ticket comes up to 2 frames after the status change. The team's other
  tickets of the frame go to its waiting soldier losses when the counts match; when they
  don't, nothing is guessed and each ticket is `Unexplained`, with the waiting players
  as candidates.

Bleed is judged from the flags at each `Tickets` message: by the game's rule on a known
layer (`GameState.bleeding_team`), and on others by the last-flag rule, where a team
bleeds once every flag but its mains is the enemy's. Drift on top of a traced ticket of
a bleeding team is `Bleed`. Missed bleed, such as bleed that stops before the team's
next ticket, shows as `Unexplained`.

Not traced yet, so `Unexplained`: area attacks, insurgency caches, outposts, and
vehicles nobody ever entered. Not supported: coop, vehicle warfare, a player who dies
and is banned in one frame, a server that overrides the starting tickets, and bugged
layers that charge no tickets.
"""

# The game rules above with their sources and measurements: dev/facts.md

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from itertools import chain
from pathlib import Path

from prdemos._game_state import (
    Flag,
    GameState,
    PlayerSnapshot,
    Status,
    VehicleSeat,
    VehicleSnapshot,
    enemy_of,
)
from prdemos._messages import (
    FlagList,
    FlagListRecord,
    FlagUpdate,
    Kill,
    MapInfo,
    Message,
    ServerDetails,
    Tickets,
    VehicleDestroyed,
)
from prdemos._reader import read
from prdemos._vehicles import ticket_cost

__all__ = [
    "Bleed",
    "Death",
    "Down",
    "Entry",
    "FlagLoss",
    "Ledger",
    "Uncharged",
    "Unexplained",
    "VehicleLoss",
    "ledger",
]

TICKET_WAIT_FRAMES = 2  # a soldier ticket comes in its change's frame or up to 2 later
UNKNOWN_WEAPON = "?"  # what the tracker writes for a Kill with no weapon
# A captured flag's cost by game mode, signed like a delta: `TICKETS_CP`, which
# skirmish overrides (gamemodes/skirmish.py:45)
_FLAG_COSTS = {"gpm_skirmish": -10}
_FLAG_COST = -30
# Teamwork score the game pays each player in a flag's trigger when the team
# captures or neutralizes it (`SCORE_CAPTURE`, `SCORE_NEUTRALIZE`)
_CAPTURE_SCORE = 50
# No bleed for the first 10 minutes of a round (`BLEED_ROUNDSTART_DELAY`)
BLEED_DELAY_SECONDS = 600
# AAS layers on the old bleed system, which bleeds from round start: their
# configs place `dummy_useOldBleedSystem`, and `updateTicketLoss` checks it
# before the delay (realityflags.py:176). The demo does not carry it.
_OLD_BLEED_LAYERS = frozenset(
    {
        ("bamyan", 32),
        ("battle_of_kerch", 32),
        ("battle_of_kerch", 64),
        ("fields_of_kassel", 64),
        ("fields_of_kassel", 128),
        ("korbach_offensive", 64),
        ("korbach_offensive", 128),
        ("kunar_province", 32),
        ("operation_soul_rebel", 16),
        ("operation_soul_rebel", 64),
        ("ramiel", 64),
        ("stalingrad", 32),
        ("stalingrad_summer", 32),
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Down:
    """A soldier going down: the first ticket of a soldier life ending.

    Wounded, or killed outright, which also yields a `Death` in the same
    frame. Named after the event rather than the tracker's `Kill`, because
    an outright death also starts with a `Down`.
    """

    frame: int
    """When the status change was seen; its ticket may come later."""
    time: float
    """Seconds since the first message of the demo, staging included."""
    victim: PlayerSnapshot
    attacker: PlayerSnapshot | None
    """From the Kill; None without one."""
    weapon: str | None
    """The Kill's weapon template; None when unknown: no Kill, or the tracker wrote '?'
    because the game gave no weapon.
    """
    revivable: bool
    """False when killed outright: no revive was possible."""
    seat: VehicleSeat | None
    """The vehicle and seat the victim was in the frame before; None on foot. The game
    takes a dead soldier out of their vehicle in the frame of the drop, so `victim` is
    never in one.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Death:
    """A soldier gone for good, the game's `PlayerDeath`.

    Gave up, bled out, finished off, killed outright, or left the server
    while up or down.
    """

    frame: int
    """When the status change was seen; its ticket may come later."""
    time: float
    """Seconds since the first message of the demo, staging included."""
    victim: PlayerSnapshot
    """A leaver as of the frame before leaving."""
    down: Down | None
    """The Down that began this life's end, with its attacker and weapon. None when up
    then leave, or when the soldier was already down as the demo first saw them. A
    revive ends the Down: it never carries over.
    """
    disconnected: bool
    """Left the server; up then leave has no Down before it."""


@dataclass(frozen=True, slots=True, kw_only=True)
class VehicleLoss:
    """A vehicle of the team destroyed: the game's `VehicleDestroyed`.

    Everyone inside dies outright, so each occupant also has a `Down` and a
    `Death` of their own in the same frame.
    """

    frame: int
    """The VehicleDestroyed message's."""
    time: float
    """Seconds since the first message of the demo, staging included."""
    vehicle: VehicleSnapshot
    """The vehicle as of the loss: occupants with their seats, and the last driver, the
    last player in seat 0, inside or not.
    """
    attacker: PlayerSnapshot | None
    """Who the game credits; None when it gave no one."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FlagLoss:
    """A flag the team held, captured by the enemy after neutralizing it.

    Charged the game mode's cost: 30 on AAS, 10 on skirmish; maps that override a flag's
    cost are not supported. The cappers are the capturing team's players whose teamwork
    score rose by 50 or more in the capture's frame: the game's capture score, paid to
    those in the flag's trigger. Rarely, a squad leader just outside the trigger or a
    player paid 50 for something else then reads as a capper; a server that scores no
    teamwork gives none.
    """

    frame: int
    """The capture's FlagUpdate message's."""
    time: float
    """Seconds since the first message of the demo, staging included."""
    flag: int
    """The map's ControlPointID; `GameState.flag(id)` has where it is."""
    capturing_team: int
    # Capture score: onCPCaptured, realityscoring.py:544; dev/facts.md
    cappers: tuple[PlayerSnapshot, ...]
    """As of the capture."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Bleed:
    """Drift on top of an explained ticket change of a team that bleeds.

    Bleed takes tickets without a message, so it folds into the team's next
    `Tickets` message. Who bleeds is judged from flag ownership at that
    message, 10 minutes into the round. Bleed the flags do not show, or that
    stops before the team's next ticket, is missed: that drift is
    `Unexplained`.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Unexplained:
    """No cause was matched to the change.

    Its delta also holds any bleed since the team's previous Tickets message, because
    the discrete amount is not written. A soldier whose down the tracker wrote with
    health 0 reads as dead, so the ticket of their later death is `Unexplained`.
    """

    candidates: tuple[PlayerSnapshot, ...] = ()
    """Players one of whom it may be."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Entry:
    """One ticket change and what caused it.

    Match on `entry.cause`, or on `Entry(cause=Down(...))` to bind ticket and cause
    fields at once. A loss (`Down`, `Death`, `VehicleLoss`, `FlagLoss`) has its own
    `frame` and `time`: for a soldier, when the status change was seen, up to 2 frames
    before its ticket; for a vehicle, its `VehicleDestroyed`; for a flag, its capture's
    `FlagUpdate`, both in the ticket's frame. Players in causes are `PlayerSnapshot`s as
    of the event, so team, squad and seat are those at that moment.
    """

    frame: int
    """Index of the frame holding the Tickets message."""
    time: float
    """Seconds since the first message of the demo, staging included."""
    team: int
    """Team whose tickets changed: 1 = opfor, 2 = blufor (see ServerDetails)."""
    delta: int
    """Signed change, negative for a loss."""
    remaining: int
    """The team's tickets after the change, clamped at 0."""
    cause: Down | Death | VehicleLoss | FlagLoss | Bleed | Unexplained


@dataclass(frozen=True, slots=True, kw_only=True)
class Uncharged:
    """A loss no ticket charged: a sign something went off.

    A soldier loss whose wait ran out, or a costed vehicle loss or charged capture
    without its ticket. The loss is the same object an entry's cause would be, so one
    `match` handles both. Losses in the seconds after a team hits 0, when the game takes
    no tickets, are left out.
    """

    loss: Down | Death | VehicleLoss | FlagLoss
    candidate: bool
    """True when the loss was offered with others to an `Unexplained` ticket, which may
    have been its own.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Ledger:
    """Every ticket change of a round, in demo order, and the losses left over.

    Facts only: summing and attributing the entries is up to the caller.
    """

    entries: tuple[Entry, ...]
    """In ticket position order: frame, message."""
    uncharged: tuple[Uncharged, ...]
    """Losses no ticket charged, oldest first. Losses whose ticket could fall after a
    team's zero, when the game takes none, are left out; a round that ends by bleed
    writes no zero, so the losses of its last seconds stay.
    """


def ledger(demo: str | Path | Iterable[Message]) -> Ledger:
    """Read a whole demo and explain its ticket changes.

    `demo` is a path to a PRdemo file or a stream of parsed messages. Eager: one pass
    over the round, nothing streamed.
    """
    messages = read(demo) if isinstance(demo, str | Path) else demo
    return _TicketTracer(messages).trace()


@dataclass(slots=True, kw_only=True, eq=False)
class _Pending:
    """A soldier loss waiting for its ticket.

    One per ticket: an outright death is a pending `Down` and a pending
    `Death`. Mutable only for `shared`, set when the loss is offered with
    others to fewer tickets.
    """

    loss: Down | Death
    killed: bool = False
    """Down: a Kill named this victim, so its ticket follows it."""
    shared: bool = False
    """Offered with others to fewer tickets: never paired alone."""

    @property
    def victim(self) -> PlayerSnapshot:
        return self.loss.victim

    @property
    def nick(self) -> str:
        return self.loss.victim.nick


type _Cause = Down | Death | VehicleLoss | FlagLoss | Bleed | Unexplained
type _EventLoss = VehicleLoss | FlagLoss  # paired with its ticket by message order


@dataclass(frozen=True, slots=True, kw_only=True)
class _TicketChange:
    """One `Tickets` message, with the team's count before it."""

    frame: int
    time: float
    team: int
    before: int
    """Clamped at 0."""
    after: int
    """Clamped at 0."""
    killed: str | None
    """Nick of the victim of the Kill written right before."""
    paired: _EventLoss | None
    """The loss its message order pairs it with."""
    bleeding: bool
    """The team bled when the message was written."""

    @property
    def delta(self) -> int:
        return self.after - self.before

    def entry(self, delta: int, remaining: int, cause: _Cause) -> Entry:
        """An entry of this change, which may hold part of its delta."""
        return Entry(
            frame=self.frame,
            time=self.time,
            team=self.team,
            delta=delta,
            remaining=remaining,
            cause=cause,
        )


# `ledger()` is the only door. Behind it `_TicketTracer` walks the round once, frame
# by frame, and charges each ticket to the soldier status change, the vehicle loss or
# the flag capture that cost it. Design: issues/2026-12-13_ticket-ledger/design.md.
class _TicketTracer:
    """Walks a round once and traces each ticket back to what cost it.

    Per frame: read the messages, compare every player's status with the
    previous frame, charge the frame's tickets, and drop losses that waited
    too long. A ticket is final at the end of its frame, so entries come out
    in ticket position order. One use: `trace()` consumes the messages.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._state = GameState(messages)
        self._remaining: dict[int, int] = {}  # team -> tickets, clamped at 0
        self._last: dict[str, PlayerSnapshot] = {}  # nick -> state a frame ago
        self._downs: dict[str, Down] = {}  # nick -> Down of the soldier now down
        self._pending: list[_Pending] = []  # oldest first
        self._entries: list[Entry] = []
        self._expired: list[_Pending] = []  # losses no ticket charged
        self._unpaired: list[_EventLoss] = []  # event losses no ticket charged
        # Frame of the first Tickets at 0 or below: the round is ending, and
        # the game takes no ticket after it (dev/facts.md, Demo and round)
        self._ending: int | None = None
        self._flag_cost = 0  # what a captured flag costs in this round's mode
        self._bleed_allowed_from = 0.0  # demo time bleed can start
        self._mains: frozenset[int] = frozenset()  # both teams' mains, by flag ID

    def trace(self) -> Ledger:
        setup = next(self._state)  # the setup step always comes first
        match setup:
            case (
                ServerDetails(
                    tickets1=team1, tickets2=team2, map=m, briefing_time=briefing
                ),
                *_,
            ):
                self._remaining = {1: max(team1, 0), 2: max(team2, 0)}
                self._flag_cost = _FLAG_COSTS.get(m.gamemode, _FLAG_COST)
                # The demo starts at briefing (dev/facts.md)
                self._bleed_allowed_from = briefing + _bleed_delay(m)
            case _:
                msg = "demo does not start with ServerDetails"
                raise ValueError(msg)
        for messages in chain([setup], self._state):
            tickets, kills = self._read(messages)
            self._record_losses(kills)
            self._charge(tickets)
            self._expire()
        self._expired.extend(self._pending)  # no ticket comes after the last frame
        uncharged = [
            Uncharged(loss=p.loss, candidate=p.shared)
            for p in self._expired
            if not self._maybe_free(p.loss.frame + TICKET_WAIT_FRAMES)
        ]
        uncharged += (
            Uncharged(loss=e, candidate=False)
            for e in self._unpaired
            if not self._maybe_free(e.frame)
        )
        return Ledger(
            entries=tuple(self._entries),
            uncharged=tuple(sorted(uncharged, key=lambda u: u.loss.frame)),
        )

    def _read(  # noqa: C901 - a dispatch in message order, one arm per message type
        self, messages: tuple[Message, ...]
    ) -> tuple[list[_TicketChange], dict[str, Kill]]:
        """The frame's tickets in message order, and its Kills by victim nick.

        Pairing by message order is decided here, while the order is at hand:
        a ticket right after a Kill or a vehicle loss of its team, or right
        before a capture of a flag its team held. A costed event loss with
        no such ticket is kept as uncharged.
        """
        tickets: list[_TicketChange] = []
        kills: dict[str, Kill] = {}
        previous: Message | None = None
        vehicle: VehicleLoss | None = None  # the loss right before, still unpaired
        takes = self._flag_takes(messages)
        for message in messages:
            if vehicle is not None and not (
                isinstance(message, Tickets) and message.team == vehicle.vehicle.team
            ):
                self._unpaired.append(vehicle)
                vehicle = None
            match message:
                case VehicleDestroyed():
                    vehicle = self._vehicle_loss(message)
                case FlagList(flags=flags):
                    self._mains = _mains(flags)
                case FlagUpdate():
                    self._pair_flag(self._flag_loss(message, takes), previous, tickets)
                case Kill(victim=slot):
                    victim = self._state.player(slot)
                    if victim is not None:
                        kills.setdefault(victim.nick, message)
                case Tickets(team=team, tickets=count):
                    before, after = self._remaining[team], max(count, 0)
                    if count <= 0 and self._ending is None:
                        self._ending = self._state.frame
                    tickets.append(
                        _TicketChange(
                            frame=self._state.frame,
                            time=self._state.time,
                            team=team,
                            before=before,
                            after=after,
                            # Against the raw count: a team at 0 still loses
                            killed=self._kill_victim(previous, team)
                            if count < before
                            else None,
                            paired=vehicle,
                            bleeding=self._bleeding(team),
                        )
                    )
                    self._remaining[team] = after
                    vehicle = None
            previous = message
        if vehicle is not None:
            self._unpaired.append(vehicle)
        return tickets, kills

    def _flag_takes(self, messages: tuple[Message, ...]) -> list[tuple[Flag, int]]:
        """The frame's captures and neutralizes, each with the team that made it.

        Both pay the players in the trigger the same score, so a capper's
        flag is known only once all of the frame's are. A neutralize is made
        by the team that did not hold the flag.
        """
        takes = []
        for message in messages:
            if isinstance(message, FlagUpdate):
                f = self._state.flag(message.id)
                if f is None:
                    continue
                if message.new_owner:
                    takes.append((f, message.new_owner))
                elif f.last_owner:
                    takes.append((f, enemy_of(f.last_owner)))
        return takes

    def _flag_loss(
        self, message: FlagUpdate, takes: list[tuple[Flag, int]]
    ) -> FlagLoss | None:
        """The loss a capture makes, if the game charges for it.

        The game charges the team that held the flag before it went neutral,
        when the other team captures (`onCPStatusChange`, realityflags.py:357).
        """
        f = self._state.flag(message.id)
        if (
            message.new_owner == 0
            or f is None
            or f.last_owner in (None, message.new_owner)
        ):
            return None
        return FlagLoss(
            frame=self._state.frame,
            time=self._state.time,
            flag=f.id,
            capturing_team=message.new_owner,
            cappers=self._cappers(f, message.new_owner, takes),
        )

    def _cappers(
        self, flag: Flag, team: int, takes: list[tuple[Flag, int]]
    ) -> tuple[PlayerSnapshot, ...]:
        """The team's players paid capture score this frame, nearest to `flag`.

        The score is written in the capture's frame. A player who joined
        this frame has no score to compare and is left out.
        """
        rivals = [f for f, t in takes if t == team]
        cappers = []
        for p in self._state.players:
            before = self._last.get(p.nick)
            if (
                p.team != team
                or before is None
                or p.teamwork_score - before.teamwork_score < _CAPTURE_SCORE
            ):
                continue
            if len(rivals) > 1:
                if p.position is None:
                    continue
                where = p.position
                if min(rivals, key=lambda f: math.dist(where, f.position)) is not flag:
                    continue
            cappers.append(p.snapshot())
        return tuple(cappers)

    def _pair_flag(
        self,
        loss: FlagLoss | None,
        previous: Message | None,
        tickets: list[_TicketChange],
    ) -> None:
        """Pair a flag loss with the ticket right before its `FlagUpdate`.

        The game takes the tickets before it fires the event the tracker
        writes the capture on, so the ticket comes first. Without that
        ticket, the loss is uncharged.
        """
        if loss is None:
            return
        last = tickets[-1] if tickets else None
        if (
            isinstance(previous, Tickets)
            and last is not None
            and last.team != loss.capturing_team
            and last.delta < 0
            and last.killed is None
            and last.paired is None
        ):
            tickets[-1] = replace(last, paired=loss)
        else:
            self._unpaired.append(loss)

    def _vehicle_loss(self, message: VehicleDestroyed) -> VehicleLoss | None:
        """The loss a `VehicleDestroyed` makes, if the game charges for it.

        The game charges a team's vehicle that is no wreck and has a cost
        (`onVehicleDestroyedTicket`, realitygamemode.py:212). A vehicle that
        vanished was not destroyed, so it costs nothing.
        """
        v = self._state.round_vehicles.get(message.id)
        if v is None or v.destroyed is None or v.vanished:
            return None
        lost = v.destroyed
        if lost.team not in (1, 2) or lost.is_wreck or not ticket_cost(lost.name):
            return None
        attacker = (
            self._state.player(message.killer) if message.is_killer_known else None
        )
        return VehicleLoss(
            frame=self._state.frame,
            time=self._state.time,
            vehicle=lost,
            attacker=attacker.snapshot() if attacker else None,
        )

    def _kill_victim(self, previous: Message | None, team: int) -> str | None:
        """Nick of the victim of a Kill written right before a team's ticket.

        The tracker's `PlayerKilled` listener runs before the game mode's,
        so a down's ticket directly follows its Kill. Only a loss pairs:
        every ticket change but bleed has its own message, so a gain right
        after a Kill is something else, and the down's ticket comes apart.
        """
        if not isinstance(previous, Kill):
            return None
        victim = self._state.player(previous.victim)
        if victim is None or victim.team != team:
            return None
        return victim.nick

    def _record_losses(self, kills: dict[str, Kill]) -> None:
        """Queue the losses from status changes since the previous frame.

        A remembered nick no longer connected has left. A player who joined
        this frame has no previous status, so no change.
        """
        now = {p.nick: p.snapshot() for p in self._state.players}
        for nick, before in self._last.items():
            after = now.get(nick)
            self._pending.extend(self._losses(before, after, kills.get(nick)))
        self._last = now

    def _losses(
        self, before: PlayerSnapshot, after: PlayerSnapshot | None, kill: Kill | None
    ) -> list[_Pending]:
        """The pending losses a status change makes, one per ticket.

        A soldier's Kill is in the frame of their drop (dev/facts.md),
        so `kill` is the frame's Kill of this victim, if any.
        """
        nick = before.nick
        now = Status.DISCONNECTED if after is None else after.status
        match before.status, now, after:
            case ((Status.UP | Status.DOWN), Status.DISCONNECTED, _):
                # The victim as of the frame before: leaving clears the squad
                return [self._death(before, disconnected=True)]
            case Status.UP, Status.DOWN, PlayerSnapshot():
                self._downs[nick] = self._down(
                    after, before.vehicle, kill, revivable=True
                )
                return [_Pending(loss=self._downs[nick], killed=kill is not None)]
            case Status.UP, Status.DEAD, PlayerSnapshot():
                self._downs[nick] = self._down(
                    after, before.vehicle, kill, revivable=False
                )
                down = _Pending(loss=self._downs[nick], killed=kill is not None)
                return [down, self._death(after, disconnected=False)]
            case Status.DOWN, Status.DEAD, PlayerSnapshot():
                return [self._death(after, disconnected=False)]
            case _:
                if now is not Status.DOWN:  # up again, dead, or gone
                    self._downs.pop(nick, None)
                return []

    def _down(
        self,
        victim: PlayerSnapshot,
        seat: VehicleSeat | None,
        kill: Kill | None,
        *,
        revivable: bool,
    ) -> Down:
        attacker = self._state.player(kill.attacker) if kill else None
        weapon = kill.weapon if kill and kill.weapon != UNKNOWN_WEAPON else None
        return Down(
            frame=self._state.frame,
            time=self._state.time,
            victim=victim,
            attacker=attacker.snapshot() if attacker else None,
            weapon=weapon,
            revivable=revivable,
            seat=seat,
        )

    def _death(self, victim: PlayerSnapshot, *, disconnected: bool) -> _Pending:
        """A pending Death, carrying the soldier's Down of this life."""
        down = self._downs.pop(victim.nick, None)
        return _Pending(
            loss=Death(
                frame=self._state.frame,
                time=self._state.time,
                victim=victim,
                down=down,
                disconnected=disconnected,
            )
        )

    def _charge(self, tickets: list[_TicketChange]) -> None:
        """Charge the frame's tickets to pending losses and emit entries.

        A ticket right after a Kill charges that victim's Down. The other soldier
        tickets of a team charge its pending losses only when they pair one to
        one; otherwise each is `Unexplained` with their players as candidates,
        and those losses are never paired alone again.
        """
        charged: dict[int, _Pending] = {}  # ticket index -> loss it charges
        for i, t in enumerate(tickets):
            down = self._killed_down(t)
            if down is not None:
                charged[i] = down
                self._pending.remove(down)
        paired = {i for i, t in enumerate(tickets) if t.paired is not None}
        candidates: dict[int, tuple[PlayerSnapshot, ...]] = {}
        for team in (1, 2):
            # A soldier ticket without its Kill is -1, more only when bleed
            # folded into it
            lone = [
                i
                for i, t in enumerate(tickets)
                if t.team == team
                and i not in charged
                and i not in paired
                and (t.delta == -1 or (t.bleeding and t.delta < -1))
            ]
            self._pair_lone(lone, team, charged, candidates)
        for i, t in enumerate(tickets):
            if i in charged:
                self._emit_charged(t, charged[i].loss, -1)
            elif t.paired is not None:
                self._emit_charged(t, t.paired, self._cost(t.paired))
            else:
                cause = Unexplained(candidates=candidates.get(i, ()))
                self._entries.append(t.entry(t.delta, t.after, cause))

    def _pair_lone(
        self,
        lone: list[int],
        team: int,
        charged: dict[int, _Pending],
        candidates: dict[int, tuple[PlayerSnapshot, ...]],
    ) -> None:
        """Charge a team's pending losses to its lone soldier tickets.

        Only one to one, where every -1 is interchangeable. A Down named by a
        Kill waits for the ticket after its Kill, so it is no candidate.
        """
        waiting = [p for p in self._pending if p.victim.team == team and not p.killed]
        if not lone or not waiting:
            return
        if len(lone) == len(waiting) and not any(p.shared for p in waiting):
            for i, p in zip(lone, waiting, strict=True):
                charged[i] = p
                self._pending.remove(p)
            return
        players = _distinct(p.victim for p in waiting)
        for p in waiting:
            p.shared = True
        for i in lone:
            candidates[i] = players

    def _killed_down(self, t: _TicketChange) -> _Pending | None:
        """The waiting Down of the victim of the Kill right before `t`."""
        if t.killed is None:
            return None
        return next(
            (p for p in self._pending if p.killed and p.nick == t.killed),
            None,
        )

    def _emit_charged(
        self, t: _TicketChange, loss: Down | Death | _EventLoss, cost: int
    ) -> None:
        """The loss's entry, after any drift folded into the same message.

        A loss costs the game's cost (1 for a soldier, the table's for a
        vehicle, the mode's for a flag), or what the team had left. Bleed
        folds into the message, so the rest is drift: `Bleed` if the team
        bleeds, else `Unexplained`. A change smaller than the cost is no bleed:
        the whole change goes to the loss, for the check to report.
        """
        cost = max(cost, -t.before)
        drift = t.delta - cost
        if drift > 0:
            cost, drift = t.delta, 0
        if drift:
            cause = Bleed() if t.bleeding else Unexplained()
            self._entries.append(t.entry(drift, t.before + drift, cause))
        self._entries.append(t.entry(cost, t.after, loss))

    def _cost(self, loss: _EventLoss) -> int:
        """What the game charges for an event loss, signed like a delta."""
        match loss:
            case VehicleLoss(vehicle=v):
                return ticket_cost(v.name)
            case FlagLoss():
                return self._flag_cost

    def _bleeding(self, team: int) -> bool:
        """Whether the team bleeds: by the game's area rule on a known layer.

        `GameState.bleeding_team` has the rule. On an unknown layer (a
        custom map or an old layout) the fallback is the last-flag rule: the
        enemy holds every flag but the team's mains. AAS flags fall in route
        order, so by then the enemy holds the team's last flag, the one that
        makes it bleed. A neutral flag the enemy held before counts as the
        enemy's: the team neutralized it back, so the enemy's route has
        passed it. A neutral flag the enemy never held, or one the team holds
        again, means no bleed.
        """
        if self._state.time < self._bleed_allowed_from:
            return False
        if self._state.bleeding_team is not None:
            return self._state.bleeding_team == team
        enemy = enemy_of(team)
        flags = [f for f in self._state.flags if f.id not in self._mains]
        return bool(flags) and all(
            f.owner == enemy or (f.owner == 0 and f.last_owner == enemy) for f in flags
        )

    def _maybe_free(self, last: int) -> bool:
        """Whether a loss whose ticket was due by frame `last` may have been free.

        Tickets later in the ending frame are still taken, so a loss whose
        whole wait lies within it or before it was owed a ticket.
        """
        return self._ending is not None and last > self._ending

    def _expire(self) -> None:
        """Drop losses whose last frame to be charged in has passed."""
        last = self._state.frame - TICKET_WAIT_FRAMES
        self._expired.extend(p for p in self._pending if p.loss.frame <= last)
        self._pending = [p for p in self._pending if p.loss.frame > last]


def _distinct(players: Iterable[PlayerSnapshot]) -> tuple[PlayerSnapshot, ...]:
    """Players once each by nick, in first-seen order."""
    seen: dict[str, PlayerSnapshot] = {}
    for p in players:
        seen.setdefault(p.nick, p)
    return tuple(seen.values())


def _mains(flags: Iterable[FlagListRecord]) -> frozenset[int]:
    """Each team's mains: its flags at round start with the smallest radius.

    For the last-flag rule on an unknown layer only; on a known layer the
    area rule needs no mains. A heuristic: a main is a flag its config makes
    uncapturable (`unableToChangeTeam`), which the demo does not carry. Its
    radius is usually unset, which the tracker writes as 1, but some are 0,
    10 or 100.
    Ties are all mains: Beirut's Russians have two, Belyaevo's Alternative
    layer three a side. An uncapturable flag bigger than the mains, as on the
    Falklands, is taken for a flag, so that team's bleed is missed.
    """
    mains: set[int] = set()
    for team in (1, 2):
        own = [f for f in flags if f.owner == team]
        smallest = min((f.radius for f in own), default=None)
        mains.update(f.id for f in own if f.radius == smallest)
    return frozenset(mains)


def _bleed_delay(m: MapInfo) -> int:
    """Seconds into the round before a team can bleed."""
    old = m.gamemode == "gpm_cq" and (m.name, m.layer) in _OLD_BLEED_LAYERS
    return 0 if old else BLEED_DELAY_SECONDS
