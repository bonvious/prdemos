"""Tests for the game state walk and the ticket ledger, on synthetic streams."""

import pytest

from prdemos import GameState
from prdemos._messages import (
    Kill,
    MapInfo,
    ServerDetails,
    TicketsTeam1,
    TicketsTeam2,
    Ticks,
)
from prdemos.tickets import Unexplained, ledger


def server_details(tickets1: int = 300, tickets2: int = 200) -> ServerDetails:
    return ServerDetails(
        version=1,
        demo_time_per_tick=0.3,
        ip_port="",
        server_name="",
        max_players=100,
        round_length=14400,
        briefing_time=0,
        map=MapInfo(name="test_map", gamemode="gpm_cq", layer=64),
        blufor_team="blu",
        opfor_team="red",
        start_time=0,
        tickets1=tickets1,
        tickets2=tickets2,
        map_size=None,
    )


class TestAdvance:
    def test_steps_split_at_ticks(self):
        kill = Kill(attacker=1, victim=2, weapon="w")
        details = server_details()
        state = GameState([details, Ticks(ticks=8), kill, Ticks(ticks=7), kill])
        seen = [(msgs, state.frame, state.time) for msgs in state.advance()]
        assert seen == [
            ((details,), 0, 0.0),
            ((kill,), 1, pytest.approx(0.32)),
            ((kill,), 2, pytest.approx(0.60)),
        ]

    def test_empty_steps_are_yielded(self):
        state = GameState([Ticks(ticks=8), Ticks(ticks=8)])
        assert [(m, state.frame) for m in state.advance()] == [
            ((), 0),
            ((), 1),
            ((), 2),
        ]


class TestLedger:
    def test_discrete_changes_become_unexplained(self):
        entries = ledger(
            [
                server_details(tickets1=300, tickets2=200),
                Ticks(ticks=8),
                TicketsTeam1(tickets=299),
                Ticks(ticks=8),
                TicketsTeam2(tickets=190),
                TicketsTeam1(tickets=295),
                Ticks(ticks=8),
                TicketsTeam2(tickets=191),
            ]
        ).entries
        assert all(type(e) is Unexplained for e in entries)
        assert [(e.frame, e.team, e.delta, e.remaining) for e in entries] == [
            (1, 1, -1, 299),
            (2, 2, -10, 190),
            (2, 1, -4, 295),
            (3, 2, 1, 191),
        ]
        assert [e.time for e in entries] == pytest.approx([0.32, 0.64, 0.64, 0.96])

    def test_tickets_before_server_details(self):
        with pytest.raises(ValueError, match="before ServerDetails"):
            ledger([TicketsTeam1(tickets=299), server_details()])

    def test_no_server_details(self):
        with pytest.raises(ValueError, match="no ServerDetails"):
            ledger([Ticks(ticks=8)])
