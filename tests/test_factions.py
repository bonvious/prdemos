"""Faction names, against a raw name as `ServerDetails` carries it."""

import pytest

from prdemos import Faction


def test_raw_name_compares_equal() -> None:
    assert Faction.FSA == "fsa"
    assert Faction("TALIBAN") is Faction.TALIBAN


def test_unlisted_name_raises() -> None:
    with pytest.raises(ValueError, match="custom_faction"):
        Faction("custom_faction")


def test_every_faction_has_a_full_name() -> None:
    assert all(f.full_name for f in Faction)
