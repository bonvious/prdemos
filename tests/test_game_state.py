"""Tests for the game state walk, on synthetic streams."""

from dataclasses import fields, replace

import pytest
from streams import TANK, enters, gets_out, joins, server_details

from prdemos import (
    GameState,
    Player,
    PlayerSnapshot,
    Status,
    Vehicle,
    VehicleSeat,
)
from prdemos._flag_table import ConfigFlag, Layer
from prdemos._messages import (
    FlagList,
    FlagListRecord,
    FlagUpdate,
    FobAdd,
    FobRemove,
    Kill,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    Position,
    RallyAdd,
    RallyRemove,
    TeamSquad,
    Ticks,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)


class TestSteps:
    def test_steps_split_at_ticks(self):
        kill = Kill(attacker=1, victim=2, weapon="w")
        details = server_details()
        state = GameState([details, Ticks(ticks=8), kill, Ticks(ticks=7), kill])
        seen = [(msgs, state.frame, state.time) for msgs in state]
        assert seen == [
            ((details,), 0, 0.0),
            ((kill,), 1, pytest.approx(0.32)),
            ((kill,), 2, pytest.approx(0.60)),
        ]

    def test_empty_steps_are_yielded(self):
        state = GameState([Ticks(ticks=8), Ticks(ticks=8)])
        assert [(m, state.frame) for m in state] == [
            ((), 0),
            ((), 1),
            ((), 2),
        ]

    def test_the_clock_counts_down_from_time_limit_plus_briefing(self):
        details = replace(server_details(), round_length=14400, briefing_time=300)
        state = GameState([details, Ticks(ticks=25)])
        assert state.clock is None  # nothing read yet
        clocks = [(state.clock, state.clock_text) for _ in state]
        assert clocks == [(14700.0, "4:05:00"), (pytest.approx(14699.0), "4:04:59")]

    def test_a_second_loop_does_not_replay(self):
        state = GameState([Ticks(ticks=8), Ticks(ticks=8)])
        first = list(state)
        assert (len(first), list(state), state.frame) == (3, [], 2)


def walk(messages: list) -> GameState:
    state = GameState(messages)
    for _ in state:
        pass
    return state


WOUNDED_IN_SQUAD = PlayerUpdateRecord(
    id=3,
    team=1,
    squad=4,
    is_squad_leader=True,
    health=-2,
    kills=5,
    score=40,
    kit_name="cf_officer",
)


class TestPlayers:
    def test_leaving_clears_soldier_kit_and_squad(self):
        state = walk(
            [
                joins(3, "a"),
                PlayerUpdate(players=[WOUNDED_IN_SQUAD]),
                PlayerRemove(id=3),
            ]
        )
        assert state.players == ()
        (a,) = state.everyone
        s = a
        assert (s.health, s.vehicle, s.squad, s.is_squad_leader) == (0, None, 0, False)
        assert (s.kit, s.team_squad) == (None, None)
        assert s.status is Status.DISCONNECTED
        assert (s.team, s.kills, s.score) == (1, 5, 40)

    def test_reconnect_brings_back_the_same_player_reset(self):
        # The tracker diffs a reconnect's first update against its defaults,
        # so health 0, squad 0 and 0 kills are not written here.
        state = GameState(
            [
                joins(3, "a"),
                PlayerUpdate(players=[WOUNDED_IN_SQUAD]),
                PlayerRemove(id=3),
                Ticks(ticks=1),
                joins(7, "a"),
                PlayerUpdate(players=[PlayerUpdateRecord(id=7, team=2)]),
            ]
        )
        next(state)
        (before,) = state.everyone
        next(state)
        (after,) = state.players
        assert after is before
        s = after
        assert (s.id, s.team, s.health, s.squad, s.kills) == (7, 2, 0, 0, 0)


class TestSquadAndKit:
    def test_team_squad_names_the_squad_as_rallies_do(self):
        state = walk([joins(3, "a"), PlayerUpdate(players=[WOUNDED_IN_SQUAD])])
        (a,) = state.players
        assert a.team_squad == TeamSquad(team=1, squad=4)
        a_alone = PlayerUpdate(players=[PlayerUpdateRecord(id=3, squad=0)])
        assert walk([joins(3, "a"), a_alone]).players[0].team_squad is None

    def test_the_kit_last_worn_stays_through_death(self):
        # The tracker writes the kit only while up, so death leaves it.
        state = walk(
            [
                joins(3, "a"),
                PlayerUpdate(
                    players=[
                        PlayerUpdateRecord(
                            id=3, is_alive=True, health=100, kit_name="cf_medic"
                        )
                    ]
                ),
                PlayerUpdate(players=[PlayerUpdateRecord(id=3, is_alive=False)]),
            ]
        )
        (a,) = state.players
        assert (a.status, a.kit) == (Status.DEAD, "cf_medic")

    def test_an_empty_kit_is_none(self):
        # The tracker's dump at the demo's start writes "" for no kit yet.
        no_kit = PlayerUpdate(players=[PlayerUpdateRecord(id=3, kit_name="")])
        assert walk([joins(3, "a"), no_kit]).players[0].kit is None


def status_after(*records: PlayerUpdateRecord) -> Status:
    state = walk([joins(3, "a"), *(PlayerUpdate(players=[r]) for r in records)])
    (a,) = state.players
    return a.status


class TestStatus:
    def test_up_soldier_below_one_hp_stays_up(self):
        # The tracker truncates health: a soldier up below 1 HP is written as 0.
        assert (
            status_after(
                PlayerUpdateRecord(id=3, is_alive=True, health=100),
                PlayerUpdateRecord(id=3, health=0),
            )
            is Status.UP
        )

    def test_down_then_dead_with_no_new_alive_flag(self):
        # The flag is already False when down, so death writes health alone.
        downed = (
            PlayerUpdateRecord(id=3, is_alive=True, health=100),
            PlayerUpdateRecord(id=3, is_alive=False, health=-2),
        )
        assert status_after(*downed) is Status.DOWN
        assert status_after(*downed, PlayerUpdateRecord(id=3, health=0)) is Status.DEAD


class TestNicks:
    def test_prefix_change_on_reconnect_is_the_same_player(self):
        state = walk([joins(3, "TAG nick"), PlayerRemove(id=3), joins(5, " nick")])
        (p,) = state.everyone
        assert state.players == (p,)
        assert (p.nick, p.prefix, p.name) == ("nick", "", " nick")

    def test_two_connected_players_with_one_nick_fail_loudly(self):
        with pytest.raises(ValueError, match="same nick"):
            walk([joins(3, "A nick"), joins(5, "B nick")])


class TestSnapshot:
    def test_snapshot_holds_every_field_of_the_player(self):
        # The two classes list the fields apart, so they must not drift.
        # Every field is off its default, so a field left out shows. The
        # live vehicle and seat become one `VehicleSeat` in the snapshot.
        a = Player(
            id=3,
            name="TAG a",
            hash="h",
            team=1,
            squad=4,
            is_squad_leader=True,
            status=Status.DOWN,
            health=-2,
            vehicle=Vehicle(id=9, name="us_tnk_m1a2"),
            seat_number=1,
            seat_name="gunner",
            score=40,
            teamwork_score=7,
            kills=5,
            deaths=2,
            position=Position(1, 2, 3),
            rotation=90,
            kit="cf_officer",
        )
        live = {f.name for f in fields(Player) if f.init}
        same = live - {"vehicle", "seat_number", "seat_name"}
        assert same | {"vehicle"} == {f.name for f in fields(PlayerSnapshot)}
        snap = a.snapshot()
        assert {n: getattr(snap, n) for n in same} == {n: getattr(a, n) for n in same}
        assert snap.vehicle == VehicleSeat(id=9, seat_number=1, seat_name="gunner")

    def test_a_kept_snapshot_stays_true_to_its_moment(self):
        a = Player(id=3, name=" a", hash=None, team=1)
        before = a.snapshot()
        assert a.snapshot() is before  # nothing changed: no new object
        a.team = 2
        assert (before.team, a.snapshot().team) == (1, 2)


IN_TANK = [enters(3, 7, 0), enters(4, 7, 1)]  # a drives, b guns


class TestVehicles:
    def test_seats_link_both_sides(self):
        state = walk([joins(3, "a"), joins(4, "b"), TANK, *IN_TANK])
        a, b = state.players
        (tank,) = state.vehicles
        assert (tank.name, tank.occupants, a.vehicle, b.vehicle) == (
            "us_tnk_m1a2",
            (a, b),
            tank,
            tank,
        )
        assert a.snapshot().vehicle == VehicleSeat(
            id=7, seat_number=0, seat_name="seat"
        )

    def test_getting_out_or_leaving_unseats_and_the_driver_is_kept(self):
        state = walk(
            [
                joins(3, "a"),
                joins(4, "b"),
                TANK,
                *IN_TANK,
                gets_out(3),
                PlayerRemove(id=4),
            ]
        )
        a, b = state.everyone
        (tank,) = state.vehicles
        assert (tank.occupants, a.vehicle, b.vehicle) == ((), None, None)
        assert tank.last_driver is a

    def test_destroyed_keeps_who_was_inside_at_the_message(self):
        # The frame's update unseats them after the event, as the tracker writes it
        state = walk(
            [
                joins(3, "a"),
                TANK,
                VehicleUpdate(vehicles=[VehicleUpdateRecord(id=7, team=2)]),
                enters(3, 7, 0, "driver"),
                Ticks(ticks=1),
                VehicleDestroyed(id=7, is_killer_known=False, killer=0),
                gets_out(3),
            ]
        )
        assert state.vehicles == ()
        tank = state.round_vehicles[7]
        assert tank.destroyed is not None
        (inside,) = tank.destroyed.occupants
        assert (inside.nick, inside.vehicle) == (
            "a",
            VehicleSeat(id=7, seat_number=0, seat_name="driver"),
        )
        assert (tank.destroyed.team, tank.occupants) == (2, ())

    def test_a_vehicle_added_twice_fails_loudly(self):
        with pytest.raises(ValueError, match="added twice"):
            walk([TANK, TANK])

    def test_a_seat_in_a_vehicle_never_added_fails_loudly(self):
        with pytest.raises(ValueError, match="never added"):
            walk([joins(3, "a"), enters(3, 7, 0)])


FOB = FobAdd(id=40, team=1, position=Position(100, 20, -300))


class TestFobs:
    def test_a_removed_fob_leaves_fobs_and_keeps_its_times(self):
        state = walk([FOB, Ticks(ticks=25), FobRemove(id=40)])
        fob = state.round_fobs[40]
        assert state.fobs == ()
        assert (fob.team, fob.position) == (1, Position(100, 20, -300))
        assert (fob.added, fob.removed) == (0.0, pytest.approx(1.0))

    def test_a_fob_added_twice_fails_loudly(self):
        with pytest.raises(ValueError, match="added twice"):
            walk([FOB, FOB])

    @pytest.mark.parametrize(
        ("stream", "error"),
        [
            ([FobRemove(id=40)], "never added"),
            ([FOB, FobRemove(id=40), FobRemove(id=40)], "removed twice"),
        ],
    )
    def test_a_stray_removal_fails_loudly(self, stream, error):
        with pytest.raises(ValueError, match=error):
            walk(stream)


SQUAD_3 = TeamSquad(team=1, squad=3)
RALLY = RallyAdd(team_squad=SQUAD_3, position=Position(50, 10, 60))


class TestRallies:
    def test_a_removed_rally_leaves_rallies_and_keeps_its_times(self):
        state = walk([RALLY, Ticks(ticks=25), RallyRemove(team_squad=SQUAD_3)])
        [rally] = state.round_rallies
        assert dict(state.rallies) == {}
        assert (rally.team_squad, rally.position) == (SQUAD_3, Position(50, 10, 60))
        assert (rally.added, rally.removed) == (0.0, pytest.approx(1.0))

    def test_a_squads_next_rally_is_a_new_one(self):
        state = walk([RALLY, RallyRemove(team_squad=SQUAD_3), Ticks(ticks=25), RALLY])
        first, second = state.round_rallies
        assert first.removed == 0.0
        assert state.rallies[SQUAD_3] is second

    def test_a_second_rally_standing_for_a_squad_fails_loudly(self):
        with pytest.raises(ValueError, match="added while one stands"):
            walk([RALLY, RALLY])

    def test_removing_a_rally_never_written_is_skipped(self):
        # One standing when the demo starts is never written
        state = walk([RallyRemove(team_squad=SQUAD_3)])
        assert (state.round_rallies, dict(state.rallies)) == ([], {})


class TestFlags:
    def test_last_owner_is_who_held_it_before_it_went_neutral(self):
        listed = FlagList(
            flags=[
                FlagListRecord(id=i, owner=o, position=Position(0, 0, 0), radius=50)
                for i, o in ((1, 0), (2, 1))
            ]
        )
        updates = [
            FlagUpdate(id=1, new_owner=2),  # neutral at the start, taken
            FlagUpdate(id=2, new_owner=0),  # team 1's, neutralized
            FlagUpdate(id=2, new_owner=2),  # and taken: team 1 pays
            FlagUpdate(id=1, new_owner=0),
            FlagUpdate(id=1, new_owner=2),  # won back: no one pays
        ]
        state = GameState([listed, *(m for u in updates for m in (Ticks(ticks=8), u))])
        seen = [[(f.owner, f.last_owner) for f in state.flags] for _ in state]
        assert seen == [
            [(0, None), (1, None)],
            [(2, None), (1, None)],
            [(2, None), (0, 1)],
            [(2, None), (2, 1)],
            [(0, 2), (2, 1)],
            [(2, 2), (2, 1)],
        ]

    def test_a_flag_never_listed_fails_loudly(self):
        with pytest.raises(ValueError, match="never listed"):
            walk([FlagUpdate(id=1, new_owner=0)])


# Mains 1 (team 1) and 2 (team 2); groups 2, 3 (two flags), 4; flag 99
# always capturable. The last flag before each main is worth 1000 to the
# enemy, those of group 3 50 to either team
AAS: Layer = {
    1: ConfigFlag((0.4, 0, 0), group=1, uncapturable=True),
    2: ConfigFlag((100.4, 0, 0), group=5, uncapturable=True),
    10: ConfigFlag((10.4, 0, 0), area=(0, 1000), group=2),
    11: ConfigFlag((20.4, 0, 0), area=(50, 50), group=3),
    12: ConfigFlag((30.4, 0, 0), area=(50, 50), group=3),
    13: ConfigFlag((40.4, 0, 0), area=(1000, 0), group=4),
    99: ConfigFlag((50.4, 0, 0), group=99),
}
START = {1: 1, 2: 2, 10: 1, 11: 0, 12: 0, 13: 2, 99: 0}


@pytest.fixture
def aas_table(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("prdemos._flag_table._table", lambda: {"aas/gpm_cq/64": AAS})


def round_on(map_name: str, *updates: tuple[int, int]) -> GameState:
    listed = FlagList(
        flags=[
            FlagListRecord(
                id=i,
                owner=o,
                position=Position(int(AAS[i].position[0]), 0, 0),
                radius=50,
            )
            for i, o in START.items()
        ]
    )
    updated = (FlagUpdate(id=i, new_owner=o) for i, o in updates)
    return walk([server_details(map_name=map_name), listed, *updated])


def attacked(state: GameState) -> dict[int, set[int]]:
    """Each attacked flag's attackers; flags nobody attacks left out."""
    return {f.id: set(f.attackers) for f in state.flags if f.attackers}


@pytest.mark.usefixtures("aas_table")
class TestMarkers:
    def test_each_team_attacks_the_group_past_those_it_holds(self) -> None:
        # Both teams can take the neutral group 3 and flag 99
        state = round_on("aas")
        assert attacked(state) == {11: {1, 2}, 12: {1, 2}, 99: {1, 2}}

    def test_a_group_counts_as_held_only_whole(self) -> None:
        state = round_on("aas", (11, 1))
        assert attacked(state) == {11: {2}, 12: {1, 2}, 99: {1, 2}}
        state = round_on("aas", (11, 1), (12, 1))
        assert attacked(state) == {11: {2}, 12: {2}, 13: {1}, 99: {1, 2}}

    def test_past_the_last_group_only_the_always_capturable_flag_is(self) -> None:
        state = round_on("aas", (11, 2), (12, 2), (10, 2), (99, 2))
        assert attacked(state) == {10: {1}, 99: {1}}

    def test_the_owner_defends_an_attacked_flag(self) -> None:
        state = round_on("aas", (11, 1), (12, 1))
        defended = {f.id: f.defender for f in state.flags if f.defender}
        # 10 is held but not attacked, 99 is attacked but neutral
        assert defended == {11: 1, 12: 1, 13: 2}

    def test_an_unknown_layer_has_no_markers(self) -> None:
        state = round_on("custom_map")
        assert all(f.attackers is None and f.defender is None for f in state.flags)


@pytest.mark.usefixtures("aas_table")
class TestBleed:
    def test_a_team_bleeds_when_the_enemy_area_is_100_and_larger(self) -> None:
        assert round_on("aas").bleeding_team == 0
        assert round_on("aas", (11, 1)).bleeding_team == 0  # 50 is too little
        assert round_on("aas", (11, 1), (12, 2)).bleeding_team == 0  # 50 to 50
        assert round_on("aas", (11, 1), (12, 1)).bleeding_team == 2

    def test_the_last_flag_before_a_main_makes_its_team_bleed(self) -> None:
        state = round_on("aas", (11, 1), (12, 1), (10, 0), (10, 2))
        assert state.bleeding_team == 1  # 1000 to 100

    def test_a_bleed_flag_is_one_whose_take_makes_the_enemy_bleed(self) -> None:
        state = round_on("aas", (11, 1))
        # Team 1 taking 12 reaches 100; team 2 taking 11 or 12 reaches 50
        assert attacked(state) == {11: {2}, 12: {1, 2}, 99: {1, 2}}
        bleed_flags = {
            f.id: set(f.bleed_target_for) for f in state.flags if f.bleed_target_for
        }
        assert bleed_flags == {12: {1}}

    def test_an_unknown_layer_has_no_bleed_rule(self) -> None:
        state = round_on("custom_map")
        assert state.bleeding_team is None
        assert all(f.bleed_target_for is None for f in state.flags)
