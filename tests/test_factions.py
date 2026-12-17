"""Faction names, against a raw name as `ServerDetails` carries it."""

import pytest

import prdemos as prd
from prdemos import Faction
from prdemos._factions import _DISPLAY_NAMES


def test_raw_name_compares_equal() -> None:
    assert Faction.SYRIAN_REBELS == "fsa"


def test_lookup_ignores_case() -> None:
    assert Faction("ChInSuRgEnT") is Faction.MILITIA


def test_lookup_of_unlisted_name_raises() -> None:
    with pytest.raises(ValueError, match="custom_faction"):
        Faction("custom_faction")


def test_name_ignores_case() -> None:
    # The `meinsurgent_vehicles` faction writes its name in lowercase
    assert prd.faction_name("meinsurgent") == "Insurgents"


def test_unlisted_name_comes_back_unchanged() -> None:
    assert prd.faction_name("custom_faction") == "custom_faction"


def test_every_faction_has_a_name() -> None:
    assert _DISPLAY_NAMES.keys() == set(Faction)
