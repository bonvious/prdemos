"""Faction names, against a raw name as `ServerDetails` carries it."""

import pytest

from prdemos import Faction


def test_raw_name_compares_equal() -> None:
    assert Faction.SYRIAN_REBELS == "fsa"
    assert Faction("TALIBAN") is Faction.TALIBAN


def test_lookup_ignores_case() -> None:
    # The `meinsurgent_vehicles` faction writes its name in lowercase
    assert Faction("meinsurgent") is Faction.INSURGENTS


def test_unlisted_name_raises() -> None:
    with pytest.raises(ValueError, match="custom_faction"):
        Faction("custom_faction")


def test_every_faction_has_a_display_name() -> None:
    assert all(f.display_name for f in Faction)
