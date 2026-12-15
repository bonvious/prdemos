"""Ticket ledger: every ticket change of a round as a typed entry.

Anchored on `Tickets` messages. The game writes one per discrete ticket change
with the new remaining count only. The entries made from one message add up to
its delta, the difference from the previous message of that team (or from the
round's start count). A message usually yields one entry; a known cost plus
bleed drift yields two. Game rules: docs/tickets.md. Design:
issues/2026-12-13_ticket-ledger/design.md.

`ledger()` is the only door. Behind it `_TicketTracer` walks the round once,
frame by frame, and charges each ticket to the soldier status change that cost
it. Vehicles, flags and area attacks come later and stay `Unexplained` until
then.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

from prdemos._game_state import GameState, PlayerState, Status
from prdemos._messages import Kill, Message, ServerDetails, Tickets
from prdemos._reader import read

__all__ = [
    "Bleed",
    "Death",
    "Down",
    "Ledger",
    "TicketEvent",
    "Uncharged",
    "Unexplained",
    "ledger",
]

TICKET_WAIT_FRAMES = 2  # a soldier ticket comes in its change's frame or up to 2 later
UNKNOWN_WEAPON = "?"  # what the tracker writes for a Kill with no weapon


@dataclass(frozen=True, slots=True, kw_only=True)
class TicketEvent:
    """Base of every ledger entry, for matching all of them at once."""

    frame: int  # index of the frame holding the Tickets message
    time: float  # seconds since the first message of the demo, staging included
    team: int  # team whose tickets changed: 1 = opfor, 2 = blufor (see ServerDetails)
    delta: int  # signed change, negative for a loss
    remaining: int  # the team's tickets after the change, clamped at 0


@dataclass(frozen=True, slots=True, kw_only=True)
class Down(TicketEvent):
    """A soldier going down: the first ticket of a soldier life ending.

    Wounded, or killed outright, which also yields a `Death` in the same
    frame. Named after the event rather than the tracker's `Kill`, because
    an outright death also starts with a `Down`.
    """

    victim: PlayerState
    attacker: PlayerState | None  # from the Kill; None without one
    # the Kill's weapon template; None when unknown: no Kill,
    # or the tracker wrote '?' because the game gave no weapon
    weapon: str | None
    revivable: bool  # False when killed outright: no revive was possible


@dataclass(frozen=True, slots=True, kw_only=True)
class Death(TicketEvent):
    """A soldier gone for good, the game's `PlayerDeath`.

    Gave up, bled out, finished off, killed outright, or left the server
    while up or down.
    """

    victim: PlayerState  # a leaver as of the frame before leaving
    downer: PlayerState | None  # attacker of the soldier's Down, if known
    disconnected: bool  # left the server; up then leave has no Down before it


@dataclass(frozen=True, slots=True, kw_only=True)
class Bleed(TicketEvent):
    """Drift on top of an explained ticket change while the team bleeds.

    Bleed takes tickets without a message, so it folds into the team's next
    `Tickets` message. None are made yet: the ledger does not know who holds
    the bleed flags, so all drift is `Unexplained`.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Unexplained(TicketEvent):
    """A change no cause was matched to.

    Its delta also holds any bleed since the team's previous Tickets message,
    because the discrete amount is not written.
    """

    candidates: tuple[PlayerState, ...] = ()  # players one of whom it may be


@dataclass(frozen=True, slots=True, kw_only=True)
class Uncharged:
    """A soldier loss no ticket charged: a sign something went off.

    The game takes no ticket once a team hits 0, so losses that may fall in
    that time are left out. Not an entry: it changed no ticket count.
    """

    kind: type[Down | Death]
    frame: int  # when the status change was seen
    time: float  # seconds since the first message of the demo, staging included
    victim: PlayerState  # a leaver as of the frame before leaving
    attacker: PlayerState | None  # Down: from the Kill; None without one
    weapon: str | None  # Down: as on `Down`
    revivable: bool  # Down: False when killed outright
    downer: PlayerState | None  # Death: attacker of the soldier's Down, if known
    disconnected: bool  # Death: left the server
    candidate: bool  # offered with others to an `Unexplained`, maybe its ticket


@dataclass(frozen=True, slots=True, kw_only=True)
class Ledger:
    """Every ticket change of a round, in demo order, and the losses left over.

    Facts only: summing and attributing the entries is up to the caller.
    """

    entries: tuple[TicketEvent, ...]  # in ticket position order: frame, message
    uncharged: tuple[Uncharged, ...]  # losses no ticket charged, oldest first


def ledger(demo: str | Path | Iterable[Message]) -> Ledger:
    """Read a whole demo and explain its ticket changes.

    `demo` is a path to a PRdemo file or a stream of parsed messages.
    """
    messages = read(demo) if isinstance(demo, str | Path) else demo
    return _TicketTracer(messages).trace()


@dataclass(slots=True, kw_only=True, eq=False)
class _Pending:
    """A soldier loss no ticket has charged yet.

    One per ticket: an outright death is a pending `Down` and a
    pending `Death`. Mutable while it waits, because the `Kill` naming the
    attacker can come after the status change.
    """

    kind: type[Down | Death]
    frame: int  # when the status change was seen
    time: float
    victim: PlayerState
    attacker: PlayerState | None = None  # Down: from the Kill
    weapon: str | None = None  # Down: from the Kill
    killed: bool = False  # Down: a Kill named this victim, so its ticket follows it
    revivable: bool = True  # Down: False when outright
    down: _Pending | None = None  # Death: the soldier's Down, for the downer
    disconnected: bool = False  # Death: left the server
    shared: bool = False  # offered with others to fewer tickets: never paired alone

    @property
    def nick(self) -> str:
        return self.victim.nick

    def published(self) -> Uncharged:
        """The loss as the ledger reports it once no ticket can charge it."""
        return Uncharged(
            kind=self.kind,
            frame=self.frame,
            time=self.time,
            victim=self.victim,
            attacker=self.attacker,
            weapon=self.weapon,
            revivable=self.revivable,
            downer=self.down.attacker if self.down else None,
            disconnected=self.disconnected,
            candidate=self.shared,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class _TicketChange:
    """One `Tickets` message, with the team's count before it."""

    frame: int
    time: float
    team: int
    before: int  # clamped at 0
    after: int  # clamped at 0
    killed: str | None  # nick of the victim of the Kill written right before

    @property
    def delta(self) -> int:
        return self.after - self.before


class _TicketTracer:
    """Walks a round once and traces each ticket back to what cost it.

    Per frame: read the messages, compare every player's status with the
    previous frame, attach each `Kill` to its victim's pending Down, charge the
    frame's tickets, and drop losses that waited too long. A ticket is
    final at the end of its frame, so entries come out in ticket position
    order. One use: `trace()` consumes the messages.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._state = GameState(messages)
        self._remaining: dict[int, int] = {}  # team -> tickets, clamped at 0
        self._last: dict[str, PlayerState] = {}  # nick -> state a frame ago
        self._downs: dict[str, _Pending] = {}  # nick -> Down of the soldier now down
        self._pending: list[_Pending] = []  # oldest first
        self._entries: list[TicketEvent] = []
        self._expired: list[_Pending] = []  # losses no ticket charged
        # Frame of the first Tickets at 0 or below: the round is ending, and
        # the game takes no ticket after it (docs/tickets.md, Round end)
        self._ending: int | None = None

    def trace(self) -> Ledger:
        steps = self._state.advance()
        setup = next(steps)  # advance() always yields the setup step
        match setup:
            case (ServerDetails(tickets1=team1, tickets2=team2), *_):
                self._remaining = {1: max(team1, 0), 2: max(team2, 0)}
            case _:
                msg = "demo does not start with ServerDetails"
                raise ValueError(msg)
        for messages in chain([setup], steps):
            tickets, kills = self._read(messages)
            self._record_losses()
            self._attach(kills)
            self._charge(tickets)
            self._expire()
        self._expired.extend(self._pending)  # no ticket comes after the last frame
        return Ledger(
            entries=tuple(self._entries),
            uncharged=tuple(
                u.published() for u in self._expired if not self._maybe_free(u)
            ),
        )

    def _read(
        self, messages: tuple[Message, ...]
    ) -> tuple[list[_TicketChange], list[Kill]]:
        """The frame's tickets in message order, and its Kills."""
        tickets: list[_TicketChange] = []
        kills: list[Kill] = []
        previous: Message | None = None
        for message in messages:
            match message:
                case Kill():
                    kills.append(message)
                case Tickets(team=team, tickets=count):
                    after = max(count, 0)
                    if count <= 0 and self._ending is None:
                        self._ending = self._state.frame
                    tickets.append(
                        _TicketChange(
                            frame=self._state.frame,
                            time=self._state.time,
                            team=team,
                            before=self._remaining[team],
                            after=after,
                            killed=self._kill_victim(previous, team),
                        )
                    )
                    self._remaining[team] = after
            previous = message
        return tickets, kills

    def _kill_victim(self, previous: Message | None, team: int) -> str | None:
        """Nick of the victim of a Kill written right before a team's ticket.

        The tracker's `PlayerKilled` listener runs before the game mode's,
        so a down's ticket directly follows its Kill.
        """
        if not isinstance(previous, Kill):
            return None
        victim = self._state.player(previous.victim)
        if victim is None or victim.state.team != team:
            return None
        return victim.nick

    def _record_losses(self) -> None:
        """Queue the losses from status changes since the previous frame.

        A remembered nick no longer connected has left. A player who joined
        this frame has no previous status, so no change.
        """
        now = {p.nick: p.state for p in self._state.players}
        for nick, before in self._last.items():
            self._pending.extend(self._losses(before, now.get(nick)))
        self._last = now

    def _losses(self, before: PlayerState, after: PlayerState | None) -> list[_Pending]:
        """The pending losses a status change makes, one per ticket."""
        frame, time = self._state.frame, self._state.time
        nick = before.nick
        now = Status.DISCONNECTED if after is None else after.status
        match before.status, now, after:
            case ((Status.UP | Status.DOWN), Status.DISCONNECTED, _):
                # The victim as of the frame before: leaving clears the squad
                down = self._downs.pop(nick, None)
                return [
                    _Pending(
                        kind=Death,
                        frame=frame,
                        time=time,
                        victim=before,
                        down=down,
                        disconnected=True,
                    )
                ]
            case Status.UP, Status.DOWN, PlayerState():
                self._downs[nick] = _Pending(
                    kind=Down, frame=frame, time=time, victim=after
                )
                return [self._downs[nick]]
            case Status.UP, Status.DEAD, PlayerState():
                down = _Pending(
                    kind=Down, frame=frame, time=time, victim=after, revivable=False
                )
                return [
                    down,
                    _Pending(
                        kind=Death, frame=frame, time=time, victim=after, down=down
                    ),
                ]
            case Status.DOWN, Status.DEAD, PlayerState():
                down = self._downs.pop(nick, None)
                return [
                    _Pending(
                        kind=Death, frame=frame, time=time, victim=after, down=down
                    )
                ]
            case _:
                if now is not Status.DOWN:  # up again, dead, or gone
                    self._downs.pop(nick, None)
                return []

    def _attach(self, kills: list[Kill]) -> None:
        """Give each Kill's attacker and weapon to its victim's waiting Down."""
        for kill in kills:
            victim = self._state.player(kill.victim)
            if victim is None:
                continue
            down = next(
                (
                    c
                    for c in self._pending
                    if c.kind is Down and c.nick == victim.nick and not c.killed
                ),
                None,
            )
            if down is None:
                continue  # a Kill that costs nothing, or its loss expired
            attacker = self._state.player(kill.attacker)
            down.attacker = attacker.state if attacker else None
            down.weapon = None if kill.weapon == UNKNOWN_WEAPON else kill.weapon
            down.killed = True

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
        candidates: dict[int, tuple[PlayerState, ...]] = {}
        for team in (1, 2):
            # A soldier ticket without its Kill is exactly -1: a bigger loss
            # could hold bleed only while the team bleeds, not known yet.
            lone = [
                i
                for i, t in enumerate(tickets)
                if t.team == team and i not in charged and t.delta == -1
            ]
            self._pair_lone(lone, team, charged, candidates)
        for i, t in enumerate(tickets):
            if i in charged:
                self._emit_charged(t, charged[i])
            else:
                self._entries.append(
                    Unexplained(
                        frame=t.frame,
                        time=t.time,
                        team=t.team,
                        delta=t.delta,
                        remaining=t.after,
                        candidates=candidates.get(i, ()),
                    )
                )

    def _pair_lone(
        self,
        lone: list[int],
        team: int,
        charged: dict[int, _Pending],
        candidates: dict[int, tuple[PlayerState, ...]],
    ) -> None:
        """Charge a team's pending losses to its lone soldier tickets.

        Only one to one, where every -1 is interchangeable. A Down named by a
        Kill waits for the ticket after its Kill, so it is no candidate.
        """
        waiting = [
            c
            for c in self._pending
            if c.victim.team == team and not (c.kind is Down and c.killed)
        ]
        if not lone or not waiting:
            return
        if len(lone) == len(waiting) and not any(c.shared for c in waiting):
            for i, u in zip(lone, waiting, strict=True):
                charged[i] = u
                self._pending.remove(u)
            return
        players = _distinct(c.victim for c in waiting)
        for u in waiting:
            u.shared = True
        for i in lone:
            candidates[i] = players

    def _killed_down(self, t: _TicketChange) -> _Pending | None:
        """The waiting Down of the victim of the Kill right before `t`."""
        if t.killed is None:
            return None
        return next(
            (
                c
                for c in self._pending
                if c.kind is Down and c.killed and c.nick == t.killed
            ),
            None,
        )

    def _emit_charged(self, t: _TicketChange, u: _Pending) -> None:
        """The loss's entry, after any drift folded into the same message.

        A soldier costs 1, or what the team had left. Drift is `Unexplained`:
        who bleeds is not known yet.
        """
        cost = max(-1, -t.before)
        drift = t.delta - cost
        if drift:
            self._entries.append(
                Unexplained(
                    frame=t.frame,
                    time=t.time,
                    team=t.team,
                    delta=drift,
                    remaining=t.before + drift,
                )
            )
        if u.kind is Down:
            self._entries.append(
                Down(
                    frame=t.frame,
                    time=t.time,
                    team=t.team,
                    delta=cost,
                    remaining=t.after,
                    victim=u.victim,
                    attacker=u.attacker,
                    weapon=u.weapon,
                    revivable=u.revivable,
                )
            )
        else:
            self._entries.append(
                Death(
                    frame=t.frame,
                    time=t.time,
                    team=t.team,
                    delta=cost,
                    remaining=t.after,
                    victim=u.victim,
                    downer=u.down.attacker if u.down else None,
                    disconnected=u.disconnected,
                )
            )

    def _maybe_free(self, u: _Pending) -> bool:
        """Whether a loss's ticket could have fallen after the round began ending.

        Tickets later in the ending frame are still taken, so a loss whose
        whole wait lies within it or before it was owed a ticket.
        """
        return self._ending is not None and u.frame + TICKET_WAIT_FRAMES > self._ending

    def _expire(self) -> None:
        """Drop losses whose last frame to be charged in has passed."""
        last = self._state.frame - TICKET_WAIT_FRAMES
        self._expired.extend(c for c in self._pending if c.frame <= last)
        self._pending = [c for c in self._pending if c.frame > last]


def _distinct(players: Iterable[PlayerState]) -> tuple[PlayerState, ...]:
    """Players once each by nick, in first-seen order."""
    seen: dict[str, PlayerState] = {}
    for p in players:
        seen.setdefault(p.nick, p)
    return tuple(seen.values())
