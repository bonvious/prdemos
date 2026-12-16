"""Matching a round's flags against its layer's config."""

from prdemos._flag_table import ConfigFlag, Layer, mismatch
from prdemos._messages import (
    FlagListRecord,
    Position,
)


def at(x: int) -> tuple[float, float, float]:
    return (x + 0.4, 0.0, 0.0)


# Mains 1 and 2; group 2 has one flag on route 0; group 3 is two flags on
# route 1, one kept, and one flag on route 2; route 2 also replaces group 2
LAYER: Layer = {
    1: ConfigFlag(at(0), group=1, uncapturable=True),
    2: ConfigFlag(at(100), group=4, uncapturable=True),
    10: ConfigFlag(at(10), group=2),
    11: ConfigFlag(at(20), group=3, keep=1, route=1),
    12: ConfigFlag(at(30), group=3, keep=1, route=1),
    21: ConfigFlag(at(40), group=3, route=2),
    22: ConfigFlag(at(50), group=2, route=2),
}


def demo(*ids: int, moved: int | None = None) -> list[FlagListRecord]:
    return [
        FlagListRecord(
            id=i,
            owner=0,
            position=Position(
                int(LAYER[i].position[0]) + (5 if i == moved else 0), 0, 0
            )
            if i in LAYER
            else Position(0, 0, 0),
            radius=100,
        )
        for i in ids
    ]


def test_a_route_pick_with_a_group_pick_fits() -> None:
    assert mismatch(LAYER, demo(1, 2, 10, 12)) is None


def test_a_routes_group_replaces_route_0s() -> None:
    assert mismatch(LAYER, demo(1, 2, 21, 22)) is None
    assert (
        mismatch(LAYER, demo(1, 2, 10, 21, 22))
        == "group 2 has 2 flags, the game keeps 1"
    )


def test_flags_the_game_would_have_deleted_do_not_fit() -> None:
    # both of a keep-1 group, two routes, no route at all
    assert (
        mismatch(LAYER, demo(1, 2, 10, 11, 12))
        == "group 3 has 2 flags, the game keeps 1"
    )
    assert mismatch(LAYER, demo(1, 2, 10, 11, 21)) == "flags of routes [1, 2]"
    assert mismatch(LAYER, demo(1, 2, 10)) == "no route picked"


def test_flags_unlike_the_config_do_not_fit() -> None:
    # a missing main, an unknown flag, a moved flag
    assert mismatch(LAYER, demo(1, 10, 12)) == "mains [2] are missing"
    assert mismatch(LAYER, demo(1, 2, 10, 12, 99)) == "flag 99 is not in the config"
    assert (
        mismatch(LAYER, demo(1, 2, 10, 12, moved=10))
        == "flag 10 is not at its config position"
    )
