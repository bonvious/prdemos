"""Tests for the ticket ledger, on synthetic streams."""

import pytest
from streams import TANK, enters, gets_out, joins, server_details

from prdemos import (
    ConfigFlag,
    Status,
    VehicleSeat,
)
from prdemos._messages import (
    FlagList,
    FlagListRecord,
    FlagUpdate,
    Kill,
    Message,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Position,
    TicketsTeam1,
    TicketsTeam2,
    Ticks,
    VehicleAdd,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)
from prdemos.tickets import (
    Death,
    Down,
    Entry,
    FlagLoss,
    Ledger,
    Unexplained,
    VehicleLoss,
    ledger,
)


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
        assert all(type(e.cause) is Unexplained for e in entries)
        assert [(e.frame, e.team, e.delta, e.remaining) for e in entries] == [
            (1, 1, -1, 299),
            (2, 2, -10, 190),
            (2, 1, -4, 295),
            (3, 2, 1, 191),
        ]
        assert [e.time for e in entries] == pytest.approx([0.32, 0.64, 0.64, 0.96])

    def test_tickets_before_server_details(self):
        with pytest.raises(ValueError, match="start with ServerDetails"):
            ledger([TicketsTeam1(tickets=299), server_details()])

    def test_no_server_details(self):
        with pytest.raises(ValueError, match="start with ServerDetails"):
            ledger([Ticks(ticks=8)])


# A round for the soldier tests: "a" (slot 3) and "c" (slot 5) on team 1,
# "b" (slot 4) on team 2, all up. Team 1 starts at 300 tickets.
A, B, C = 3, 4, 5


def play(
    *frames: list,
    tickets1: int = 300,
    gamemode: str = "gpm_cq",
    map_name: str = "test_map",
) -> Ledger:
    """Ledger of the setup step, then one frame per list of messages."""
    setup = [
        server_details(tickets1=tickets1, gamemode=gamemode, map_name=map_name),
        joins(A, "a"),
        joins(B, "b"),
        joins(C, "c"),
        PlayerUpdate(
            players=[
                PlayerUpdateRecord(id=slot, team=team, is_alive=True, health=100)
                for slot, team in ((A, 1), (B, 2), (C, 1))
            ]
        ),
    ]
    return ledger(setup + [m for f in frames for m in (Ticks(ticks=8), *f)])


def downed(slot: int) -> PlayerUpdate:
    return PlayerUpdate(
        players=[PlayerUpdateRecord(id=slot, is_alive=False, health=-2)]
    )


def killed_outright(slot: int) -> PlayerUpdate:
    return PlayerUpdate(players=[PlayerUpdateRecord(id=slot, is_alive=False, health=0)])


def revived(slot: int) -> PlayerUpdate:
    return PlayerUpdate(players=[PlayerUpdateRecord(id=slot, is_alive=True, health=50)])


def finished(slot: int) -> PlayerUpdate:
    """Down to dead: the alive flag is already False, so health alone."""
    return PlayerUpdate(players=[PlayerUpdateRecord(id=slot, health=0)])


def kill(victim: int, weapon: str = "rifle") -> Kill:
    return Kill(attacker=B, victim=victim, weapon=weapon)


def rows(entries: tuple[Entry, ...]) -> list[tuple]:
    """Entries as plain tuples: cause, frame, delta, remaining, then cause fields."""
    out: list[tuple] = []
    for e in entries:
        head = (type(e.cause).__name__, e.frame, e.delta, e.remaining)
        match e.cause:
            case Down(victim=v, attacker=a, weapon=w, revivable=r):
                out.append((*head, v.nick, a.nick if a else None, w, r))
            case Death(victim=v, down=d, disconnected=x):
                downer = d.attacker if d else None
                out.append((*head, v.nick, downer.nick if downer else None, x))
            case VehicleLoss(vehicle=v, attacker=a):
                inside = tuple(p.nick for p in v.occupants)
                driver = v.last_driver.nick if v.last_driver else None
                out.append((*head, v.name, a.nick if a else None, inside, driver))
            case FlagLoss(flag=f, capturing_team=by):
                out.append((*head, f, by))
            case Unexplained(candidates=c):
                out.append((*head, tuple(p.nick for p in c)))
    return out


D = 6  # "d", for a test that needs a second player on team 2


def on_team(slot: int, team: int) -> PlayerUpdate:
    record = PlayerUpdateRecord(id=slot, team=team, is_alive=True, health=100)
    return PlayerUpdate(players=[record])


def scored(slot: int, teamwork: int, at: Position | None = None) -> PlayerUpdate:
    """The player's teamwork score is now `teamwork`, standing `at`."""
    record = PlayerUpdateRecord(id=slot, teamwork_score=teamwork, position=at)
    return PlayerUpdate(players=[record])


def cappers(loss: object) -> list[str]:
    assert isinstance(loss, FlagLoss)
    return [p.nick for p in loss.cappers]


def who(loss: Down | Death | VehicleLoss | FlagLoss) -> str:
    """A loss's victim, its vehicle's name, or its flag."""
    match loss:
        case VehicleLoss(vehicle=v):
            return v.name
        case FlagLoss(flag=f):
            return f"flag {f}"
        case _:
            return loss.victim.nick


class TestSoldierTickets:
    @pytest.mark.parametrize(("written", "weapon"), [("rifle", "rifle"), ("?", None)])
    def test_down_after_kill_takes_attacker_and_weapon(self, written, weapon):
        # The tracker writes "?" when the game gives no weapon.
        result = play([kill(A, written), TicketsTeam1(tickets=299), downed(A)])
        assert rows(result.entries) == [("Down", 1, -1, 299, "a", "b", weapon, True)]

    def test_a_gain_after_a_kill_is_not_its_down(self):
        # Every change but bleed has its own message, so this one is no -1.
        result = play([kill(A), TicketsTeam1(tickets=310), downed(A)])
        assert rows(result.entries) == [("Unexplained", 1, 10, 310, ())]
        assert [who(u.loss) for u in result.uncharged] == ["a"]

    def test_down_without_kill_takes_a_lone_ticket(self):
        result = play([TicketsTeam1(tickets=299), downed(A)])
        assert rows(result.entries) == [("Down", 1, -1, 299, "a", None, None, True)]

    def test_outright_death_is_a_down_and_a_death(self):
        result = play(
            [
                kill(A),
                TicketsTeam1(tickets=299),
                TicketsTeam1(tickets=298),
                killed_outright(A),
            ]
        )
        assert rows(result.entries) == [
            ("Down", 1, -1, 299, "a", "b", "rifle", False),
            ("Death", 1, -1, 298, "a", "b", False),
        ]

    def test_ticket_after_kill_goes_to_its_victim(self):
        # Two downs of one team in a frame: the Kill decides, not the order.
        result = play(
            [
                TicketsTeam1(tickets=299),
                kill(A),
                TicketsTeam1(tickets=298),
                downed(C),
                downed(A),
            ]
        )
        assert rows(result.entries) == [
            ("Down", 1, -1, 299, "c", None, None, True),
            ("Down", 1, -1, 298, "a", "b", "rifle", True),
        ]

    @pytest.mark.parametrize("late", [0, 1, 2])
    def test_death_ticket_up_to_two_frames_late(self, late):
        frames: list[list[Message]] = [
            [kill(A), TicketsTeam1(tickets=299), downed(A)],
            [finished(A)],
            *[[] for _ in range(late)],
        ]
        frames[-1].append(TicketsTeam1(tickets=298))
        result = play(*frames)
        assert rows(result.entries)[-1] == ("Death", 2 + late, -1, 298, "a", "b", False)

    def test_death_ticket_three_frames_late_charges_nothing(self):
        result = play(
            [kill(A), TicketsTeam1(tickets=299), downed(A)],
            [finished(A)],
            [],
            [],
            [TicketsTeam1(tickets=298)],
        )
        assert rows(result.entries)[-1] == ("Unexplained", 5, -1, 298, ())
        (u,) = result.uncharged
        assert isinstance(u.loss, Death)
        assert (u.loss.frame, u.loss.victim.nick) == (2, "a")
        assert u.loss.down is not None
        assert u.loss.down.attacker is not None
        assert u.loss.down.attacker.nick == "b"

    def test_leaving_while_up_is_a_death(self):
        result = play([PlayerRemove(id=A), TicketsTeam1(tickets=299)])
        assert rows(result.entries) == [("Death", 1, -1, 299, "a", None, True)]
        # The victim as of the frame before: still up, on its team
        death = result.entries[0].cause
        assert isinstance(death, Death)
        assert (death.victim.status, death.victim.team) == (Status.UP, 1)

    def test_leaving_while_down_names_the_downer(self):
        result = play(
            [kill(A), TicketsTeam1(tickets=299), downed(A)],
            [PlayerRemove(id=A), TicketsTeam1(tickets=298)],
        )
        assert rows(result.entries)[-1] == ("Death", 2, -1, 298, "a", "b", True)

    def test_death_carries_its_down(self):
        # The weapon of a kill lives on the Down; the Death reaches it there
        result = play(
            [kill(A, weapon="mortar"), TicketsTeam1(tickets=299), downed(A)],
            [finished(A), TicketsTeam1(tickets=298)],
        )
        down, death = (e.cause for e in result.entries)
        assert isinstance(death, Death)
        assert death.down is down
        assert death.down.weapon == "mortar"

    def test_revive_ends_the_down(self):
        # Revived, then gone up: the earlier Down is not this death's
        result = play(
            [kill(A, weapon="mortar"), TicketsTeam1(tickets=299), downed(A)],
            [revived(A)],
            [PlayerRemove(id=A), TicketsTeam1(tickets=298)],
        )
        death = result.entries[-1].cause
        assert isinstance(death, Death)
        assert death.down is None

    def test_leaving_dead_costs_nothing(self):
        result = play(
            [kill(A), TicketsTeam1(tickets=299), downed(A)],
            [finished(A), TicketsTeam1(tickets=298)],
            [PlayerRemove(id=A)],
            [],
            [],
        )
        assert len(result.entries) == 2
        assert result.uncharged == ()

    def test_more_losses_than_tickets_give_candidates(self):
        # Nothing is guessed, and the shared losses are never charged alone later.
        result = play(
            [TicketsTeam1(tickets=299), downed(A), downed(C)],
            [TicketsTeam1(tickets=298)],
        )
        assert rows(result.entries) == [
            ("Unexplained", 1, -1, 299, ("a", "c")),
            ("Unexplained", 2, -1, 298, ("a", "c")),
        ]
        assert [(who(u.loss), u.candidate) for u in result.uncharged] == [
            ("a", True),
            ("c", True),
        ]

    def test_drift_on_a_charged_ticket_is_unexplained(self):
        # Bleed folds into the next message; who bleeds is not known yet.
        result = play([kill(A), TicketsTeam1(tickets=297), downed(A)])
        assert rows(result.entries) == [
            ("Unexplained", 1, -2, 298, ()),
            ("Down", 1, -1, 297, "a", "b", "rifle", True),
        ]

    def test_cost_is_capped_at_tickets_left(self):
        result = play(
            [
                kill(A),
                TicketsTeam1(tickets=0),
                kill(C),
                TicketsTeam1(tickets=-1),
                downed(A),
                downed(C),
            ],
            tickets1=1,
        )
        assert rows(result.entries) == [
            ("Down", 1, -1, 0, "a", "b", "rifle", True),
            ("Down", 1, 0, 0, "c", "b", "rifle", True),
        ]

    @pytest.mark.parametrize("frames_after", [0, 3], ids=["round ends", "expired"])
    def test_a_loss_no_ticket_charges_is_uncharged(self, frames_after):
        # As in the 5 s after the round starts ending, when the game takes none.
        result = play([downed(A)], *[[]] * frames_after)
        assert result.entries == ()
        (u,) = result.uncharged
        assert isinstance(u.loss, Down)
        assert (u.loss.frame, u.loss.victim.nick, u.loss.revivable) == (1, "a", True)

    @pytest.mark.parametrize(("down_frame", "listed"), [(2, True), (3, False)])
    def test_losses_that_may_fall_after_a_team_hits_zero_are_left_out(
        self, down_frame, listed
    ):
        # Team 1 hits 0 in frame 4; the game takes no ticket after that frame.
        frames: list[list[Message]] = [[] for _ in range(5)]
        frames[down_frame - 1].append(downed(C))
        frames[3] += [kill(A), TicketsTeam1(tickets=0), downed(A)]
        result = play(*frames, tickets1=1)
        assert rows(result.entries) == [("Down", 4, -1, 0, "a", "b", "rifle", True)]
        assert [who(u.loss) for u in result.uncharged] == (["c"] if listed else [])


# A team 1 tank, id 7, for the vehicle tests: "a" drives, "c" guns.
TANK_IN_PLAY = [
    TANK,
    VehicleUpdate(vehicles=[VehicleUpdateRecord(id=7, team=1, health=1000)]),
    enters(A, 7, 0),
    enters(C, 7, 1),
]


def destroyed(killer: int | None = B) -> VehicleDestroyed:
    known = killer is not None
    return VehicleDestroyed(id=7, is_killer_known=known, killer=killer or 0)


def dies_inside(slot: int) -> PlayerUpdate:
    """Outright death, and out of the vehicle in the same update."""
    record = PlayerUpdateRecord(
        id=slot, is_alive=False, health=0, vehicle=PlayerVehicle(id=-1)
    )
    return PlayerUpdate(players=[record])


class TestVehicleTickets:
    def test_vehicle_loss_and_its_casualties(self):
        # The vehicle's ticket comes right after its message; each occupant
        # dies outright, a Down after their Kill and a Death.
        result = play(
            TANK_IN_PLAY,
            [
                destroyed(),
                TicketsTeam1(tickets=290),
                kill(A, "tank_shell"),
                TicketsTeam1(tickets=289),
                kill(C, "tank_shell"),
                TicketsTeam1(tickets=288),
                TicketsTeam1(tickets=287),
                TicketsTeam1(tickets=286),
                dies_inside(A),
                dies_inside(C),
            ],
        )
        assert rows(result.entries) == [
            ("VehicleLoss", 2, -10, 290, "us_tnk_m1a2", "b", ("a", "c"), "a"),
            ("Down", 2, -1, 289, "a", "b", "tank_shell", False),
            ("Down", 2, -1, 288, "c", "b", "tank_shell", False),
            ("Death", 2, -1, 287, "a", "b", False),
            ("Death", 2, -1, 286, "c", "b", False),
        ]
        assert result.uncharged == ()

    def test_a_down_keeps_the_seat_the_game_took_the_victim_out_of(self):
        # C is shot out of the gun of a tank that survives; A got out first.
        result = play(
            TANK_IN_PLAY,
            [gets_out(A)],
            [
                kill(A),
                TicketsTeam1(tickets=299),
                kill(C),
                TicketsTeam1(tickets=298),
                killed_outright(A),
                dies_inside(C),
            ],
        )
        seats = {
            e.cause.victim.nick: e.cause.seat
            for e in result.entries
            if isinstance(e.cause, Down)
        }
        assert seats == {
            "a": None,
            "c": VehicleSeat(id=7, seat_number=1, seat_name="seat"),
        }

    def test_an_empty_vehicle_names_its_last_driver(self):
        result = play(
            TANK_IN_PLAY,
            [gets_out(A), gets_out(C)],
            [destroyed(killer=None), TicketsTeam1(tickets=290)],
        )
        assert rows(result.entries) == [
            ("VehicleLoss", 3, -10, 290, "us_tnk_m1a2", None, (), "a")
        ]

    def test_wrecks_and_free_vehicles_cost_nothing(self):
        wreck = VehicleUpdate(vehicles=[VehicleUpdateRecord(id=7, health=-1)])
        rib = VehicleAdd(id=8, name="boat_rib_gpmg_m240b", max_health=100)
        result = play(
            [*TANK_IN_PLAY, rib, enters(B, 8, 0)],
            [wreck],
            [destroyed(), VehicleDestroyed(id=8, is_killer_known=False, killer=0)],
        )
        assert (result.entries, result.uncharged) == ((), ())

    def test_a_vehicle_vanished_at_the_tracker_update_costs_nothing(self):
        # Written after the frame's PlayerUpdate: the tracker's own removal
        result = play(TANK_IN_PLAY, [gets_out(A), destroyed(killer=None)])
        assert (result.entries, result.uncharged) == ((), ())

    def test_a_costed_loss_with_no_ticket_is_uncharged(self):
        result = play(TANK_IN_PLAY, [destroyed()])
        assert result.entries == ()
        (u,) = result.uncharged
        assert (who(u.loss), u.loss.frame, u.candidate) == ("us_tnk_m1a2", 2, False)

    def test_drift_on_a_vehicle_ticket_is_split_off(self):
        # Bleed folds into the message; the table cost goes to the vehicle.
        result = play(TANK_IN_PLAY, [destroyed(), TicketsTeam1(tickets=288)])
        assert [
            (type(e.cause).__name__, e.delta, e.remaining) for e in result.entries
        ] == [
            ("Unexplained", -2, 298),
            ("VehicleLoss", -10, 288),
        ]


# Flag 1 held by team 1, flag 2 neutral at the start.
FLAGS = FlagList(
    flags=[
        FlagListRecord(id=i, owner=o, position=Position(0, 0, 0), radius=50)
        for i, o in ((1, 1), (2, 0))
    ]
)


class TestFlagTickets:
    def test_capture_after_neutralize_charges_the_ticket_right_before(self):
        result = play(
            [FLAGS],
            [FlagUpdate(id=1, new_owner=0)],
            [TicketsTeam1(tickets=270), FlagUpdate(id=1, new_owner=2)],
        )
        assert rows(result.entries) == [("FlagLoss", 3, -30, 270, 1, 2)]

    @pytest.mark.parametrize(
        ("gamemode", "cost"), [("gpm_cq", -30), ("gpm_skirmish", -10)]
    )
    def test_a_flag_costs_its_modes_amount_and_drift_splits_off(self, gamemode, cost):
        result = play(
            [FLAGS],
            [FlagUpdate(id=1, new_owner=0)],
            [TicketsTeam1(tickets=300 + cost - 2), FlagUpdate(id=1, new_owner=2)],
            gamemode=gamemode,
        )
        assert rows(result.entries) == [
            ("Unexplained", 3, -2, 298, ()),
            ("FlagLoss", 3, cost, 298 + cost, 1, 2),
        ]

    def test_only_a_capture_the_game_charges_is_owed_a_ticket(self):
        result = play(
            [FLAGS],
            [FlagUpdate(id=2, new_owner=1)],  # neutral at the start: free
            [FlagUpdate(id=1, new_owner=0)],
            [FlagUpdate(id=1, new_owner=1)],  # won back: free
            [FlagUpdate(id=1, new_owner=0)],
            [FlagUpdate(id=1, new_owner=2)],  # taken, and no ticket
        )
        assert result.entries == ()
        assert [(who(u.loss), u.loss.frame) for u in result.uncharged] == [
            ("flag 1", 6)
        ]

    def test_the_cappers_are_the_capturing_team_paid_capture_score(self):
        # b is paid 50 plus a squad leader bonus. d, b's squad leader outside
        # the flag, gets the bonus only; a, on the team that lost the flag,
        # earns 50 too. Score paid a frame early does not count.
        result = play(
            [FLAGS, joins(D, "d"), on_team(D, 2)],
            [FlagUpdate(id=1, new_owner=0), scored(B, 50)],
            [
                TicketsTeam1(tickets=270),
                FlagUpdate(id=1, new_owner=2),
                scored(B, 112),
                scored(D, 12),
                scored(A, 50),
            ],
        )
        assert cappers(result.entries[0].cause) == ["b"]

    def test_cappers_of_flags_taken_in_one_frame_go_to_the_nearest(self):
        # b and d of team 2 are paid in the frame team 2 captures flag 1 and
        # neutralizes flag 2, each standing at one of them.
        far_apart = FlagList(
            flags=[
                FlagListRecord(id=1, owner=1, position=Position(0, 0, 0), radius=50),
                FlagListRecord(id=2, owner=1, position=Position(900, 0, 0), radius=50),
            ]
        )
        result = play(
            [far_apart, joins(D, "d"), on_team(D, 2)],
            [FlagUpdate(id=1, new_owner=0)],
            [
                TicketsTeam1(tickets=270),
                FlagUpdate(id=1, new_owner=2),
                FlagUpdate(id=2, new_owner=0),
                scored(B, 50, at=Position(10, 0, 0)),
                scored(D, 50, at=Position(880, 0, 0)),
            ],
        )
        assert cappers(result.entries[0].cause) == ["b"]


# Mains 1 and 2, then flag 3 held by team 1 and flag 4 neutral
AAS = FlagList(
    flags=[
        FlagListRecord(id=i, owner=o, position=Position(0, 0, 0), radius=r)
        for i, o, r in ((1, 1, 1), (2, 2, 1), (3, 1, 50), (4, 0, 50))
    ]
)
# Team 2 captures flag 3 from team 1, then the neutral flag 4: team 1 has its
# main only. Frames 1 to 4; the flag costs team 1 30 tickets.
ALL_BUT_MAIN = [
    [AAS],
    [FlagUpdate(id=3, new_owner=0)],
    [TicketsTeam1(tickets=270), FlagUpdate(id=3, new_owner=2)],
    [FlagUpdate(id=4, new_owner=2)],
]
# 600 s of 0.04 s ticks, as its own frame: the next frame is 2 later
TEN_MINUTES = [Ticks(ticks=15_000)]


def causes(result: Ledger) -> list[tuple]:
    return [
        (type(e.cause).__name__, e.frame, e.delta, e.remaining) for e in result.entries
    ]


class TestBleed:
    def test_drift_is_bleed_once_the_enemy_holds_every_flag_but_the_main(self):
        result = play(
            *ALL_BUT_MAIN, TEN_MINUTES, [kill(A), TicketsTeam1(tickets=267), downed(A)]
        )
        assert causes(result)[1:] == [("Bleed", 7, -2, 268), ("Down", 7, -1, 267)]

    def test_no_bleed_in_the_first_ten_minutes(self):
        result = play(*ALL_BUT_MAIN, [kill(A), TicketsTeam1(tickets=267), downed(A)])
        assert causes(result)[1:] == [("Unexplained", 5, -2, 268), ("Down", 5, -1, 267)]

    def test_no_bleed_while_a_flag_is_neutral(self):
        result = play(
            *ALL_BUT_MAIN[:3],
            TEN_MINUTES,
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
        )
        assert causes(result)[1][0] == "Unexplained"

    def test_a_flag_the_team_neutralizes_back_still_counts_as_the_enemys(self):
        result = play(
            *ALL_BUT_MAIN,
            TEN_MINUTES,
            [FlagUpdate(id=3, new_owner=0)],
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
        )
        assert causes(result)[1][0] == "Bleed"

    def test_holding_a_flag_again_stops_the_bleed(self):
        result = play(
            *ALL_BUT_MAIN,
            TEN_MINUTES,
            [FlagUpdate(id=3, new_owner=0)],
            [FlagUpdate(id=3, new_owner=1)],
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
        )
        assert causes(result)[1][0] == "Unexplained"

    def test_mains_are_each_teams_smallest_flags_ties_included(self):
        # Team 1 has two mains of radius 1, team 2 one of radius 10
        mains = FlagList(
            flags=[
                FlagListRecord(id=i, owner=o, position=Position(0, 0, 0), radius=r)
                for i, o, r in (
                    (1, 1, 1),
                    (5, 1, 1),
                    (2, 2, 10),
                    (3, 1, 50),
                    (4, 0, 50),
                )
            ]
        )
        result = play(
            [mains],
            *ALL_BUT_MAIN[1:],
            TEN_MINUTES,
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
        )
        assert causes(result)[1][0] == "Bleed"

    def test_a_soldier_ticket_without_its_kill_holds_the_bleed(self):
        result = play(
            *ALL_BUT_MAIN, TEN_MINUTES, [TicketsTeam1(tickets=268), downed(A)]
        )
        assert causes(result)[1:] == [("Bleed", 7, -1, 269), ("Down", 7, -1, 268)]

    def test_old_bleed_system_layers_bleed_from_round_start(self):
        result = play(
            *ALL_BUT_MAIN,
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
            map_name="fields_of_kassel",
        )
        assert causes(result)[1][0] == "Bleed"

    def test_on_a_known_layer_the_area_rule_decides(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The ALL_BUT_MAIN flags, worth 30 each to team 2: holding both is
        # 60, short of the 100 that makes team 1 bleed
        layer = {
            1: ConfigFlag((0, 0, 0), uncapturable=True),
            2: ConfigFlag((0, 0, 0), uncapturable=True),
            3: ConfigFlag((0, 0, 0), area=(0, 30), group=2),
            4: ConfigFlag((0, 0, 0), area=(0, 30), group=2),
        }
        monkeypatch.setattr(
            "prdemos._flag_table._table", lambda: {"known/gpm_cq/64": layer}
        )
        result = play(
            *ALL_BUT_MAIN,
            TEN_MINUTES,
            [kill(A), TicketsTeam1(tickets=267), downed(A)],
            map_name="known",
        )
        assert causes(result)[1][0] == "Unexplained"
