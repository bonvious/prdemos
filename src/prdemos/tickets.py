"""Ticket ledger: every ticket change of a round as a typed entry.

Anchored on `Tickets` messages. The game writes one per discrete ticket change
with the new remaining count, so each message becomes exactly one entry whose
delta is the difference from the previous message of that team, or from the
round's start count for the first one. Game rules: docs/tickets.md. Design:
issues/2026-12-13_ticket-ledger/design.md.

Construction has two seams. Capture walks `GameState.advance()` once and keeps
the facts matching needs. Match turns those facts into entries and is pure.
No causes are matched yet, so every change is `Unexplained`, bleed included.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from prdemos._game_state import GameState
from prdemos._messages import Message, ServerDetails, Tickets
from prdemos._reader import read

__all__ = ["Ledger", "TicketEvent", "Unexplained", "ledger"]


@dataclass(frozen=True, slots=True, kw_only=True)
class TicketEvent:
    """Base of every ledger entry, for matching all of them at once."""

    frame: int  # index of the frame holding the Tickets message
    time: float  # seconds since the first message of the demo, staging included
    team: int  # team whose tickets changed: 1 = opfor, 2 = blufor (see ServerDetails)
    delta: int  # signed change, negative for a loss
    remaining: int  # the team's tickets after the change


@dataclass(frozen=True, slots=True, kw_only=True)
class Unexplained(TicketEvent):
    """A change no cause was matched to.

    Its delta also holds any bleed since the team's previous Tickets message,
    because without a cause the discrete amount is unknown.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Ledger:
    """Every ticket change of a round, in demo order.

    Facts only: summing and attributing the entries is up to the caller.
    """

    entries: tuple[TicketEvent, ...]  # in demo order


@dataclass(frozen=True, slots=True, kw_only=True)
class _TicketsReading:
    frame: int
    time: float
    team: int
    remaining: int


@dataclass(frozen=True, slots=True, kw_only=True)
class _Capture:
    start: dict[int, int]  # team -> tickets at round start
    tickets: tuple[_TicketsReading, ...]


def ledger(demo: str | Path | Iterable[Message]) -> Ledger:
    """Read a whole demo and explain its ticket changes.

    `demo` is a path to a PRdemo file or a stream of parsed messages.
    """
    messages = read(demo) if isinstance(demo, str | Path) else demo
    capture = _capture(GameState(messages))
    entries = _match(capture)
    _check_sums(capture, entries)
    return Ledger(entries=entries)


def _capture(state: GameState) -> _Capture:
    start: dict[int, int] | None = None
    tickets: list[_TicketsReading] = []
    for messages in state.advance():
        for message in messages:
            match message:
                case ServerDetails(tickets1=t1, tickets2=t2):
                    start = {1: t1, 2: t2}
                case Tickets(team=team, tickets=remaining):
                    if start is None:
                        msg = "Tickets message before ServerDetails"
                        raise ValueError(msg)
                    tickets.append(
                        _TicketsReading(
                            frame=state.frame,
                            time=state.time,
                            team=team,
                            remaining=remaining,
                        )
                    )
    if start is None:
        msg = "demo has no ServerDetails"
        raise ValueError(msg)
    return _Capture(start=start, tickets=tuple(tickets))


def _match(capture: _Capture) -> tuple[TicketEvent, ...]:
    previous = dict(capture.start)
    entries: list[TicketEvent] = []
    for reading in capture.tickets:
        delta = reading.remaining - previous[reading.team]
        previous[reading.team] = reading.remaining
        entries.append(
            Unexplained(
                frame=reading.frame,
                time=reading.time,
                team=reading.team,
                delta=delta,
                remaining=reading.remaining,
            )
        )
    return tuple(entries)


def _check_sums(capture: _Capture, entries: tuple[TicketEvent, ...]) -> None:
    """Raise if a team's entries don't add up to its start-to-end change.

    A mismatch is a matcher bug, never bad input.
    """
    end = dict(capture.start)
    for reading in capture.tickets:
        end[reading.team] = reading.remaining
    for team, start in capture.start.items():
        total = sum(e.delta for e in entries if e.team == team)
        change = end[team] - start
        if total != change:
            msg = f"team {team}: entries sum to {total}, tickets changed by {change}"
            raise AssertionError(msg)
