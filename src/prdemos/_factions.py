"""Faction names as demos write them, and as the game shows them.

A layer picks its two factions and the game sets each one's team name
(`gameLogic.setTeamName` in the game's `Factions/faction_init.con`); the
tracker writes those as `ServerDetails.opfor_team` and `blufor_team`
(`bf2.gameLogic.getTeamName`, `realitytracker.py:256`). The members are the
names `faction_init.con` sets, plus `CHMOON` and `PLMOON` from Andromeda,
an April Fools map whose factions are not in a regular install; the same 34
are all that 26,728 demos from 2023 to 2026 carry
(`scripts/spikes/factions.py`). Display names are the game's English
`ARMY_<name>` strings (`localization/english/pr.utxt`, `z_bf2.utxt`).
"""

from enum import StrEnum


class Faction(StrEnum):
    """A faction's team name, its value as the demo writes it.

    A member compares equal to its raw name, case included, so `details.opfor_team ==
    Faction.TALIBAN` and `match` work without conversion. The message fields stay `str`:
    an old or custom layer can carry a name that is not listed.

    `Faction(name)` ignores case, as the game does: `Faction("chinsurgent")` is
    `MILITIA`, and an unlisted name raises `ValueError`. Only the lookup folds case:
    `in` and `==` stay exact, so `"chinsurgent" in Faction` is false and
    `Faction("chinsurgent") == "chinsurgent"` too.

    The members are the names the game's faction setup can set, plus the two factions of
    the Andromeda April Fools map; demos from 2023 to 2026 carry these 34 and no others.
    Things the names do not tell:

    - `US` is the US Marine Corps and `USA` the US Army.
    - A faction is not tied to a side: `fsa` is opfor on some layers and blufor on
      others.
    - A layer's factions change between game versions: Assault on Grozny went from
      `CHinsurgent` vs `RU` to `chechen90` vs `RU90`, and `SAF` replaced `MEC` and `RU`
      on the Syrian maps. Take the factions from the demo, not from the layer.
    - `meinsurgent` does not compare equal to `INSURGENTS`, but `Faction("meinsurgent")`
      finds it.
    """

    @classmethod
    def _missing_(cls, value: object) -> Faction | None:
        # Called by `Faction(value)` when no value matches exactly
        if isinstance(value, str):
            return _BY_FOLDED.get(value.casefold())
        return None

    # Modern armies
    BRITAIN = "GB"
    CANADA = "CF"
    CHINA = "CH"
    FRANCE = "FR"
    GERMANY = "GER"
    ISRAEL = "IDF"
    MEC = "MEC"
    NETHERLANDS = "NL"
    POLAND = "PL"
    RUSSIA = "RU"
    SYRIA = "SAF"
    US_ARMY = "USA"
    USMC = "US"
    # Modern irregulars
    ARF = "ARF"
    HAMAS = "HAMAS"
    INSURGENTS = "MEInsurgent"
    MILITIA = "CHinsurgent"
    SYRIAN_REBELS = "fsa"
    TALIBAN = "TALIBAN"
    # Falklands 1982
    ARGENTINA_82 = "ARG82"
    BRITAIN_82 = "GB82"
    # Chechnya and Bosnia, 1990s
    CHECHENS_90 = "chechen90"
    MILITIA_90 = "CHinsurgent90"
    RUSSIA_90 = "RU90"
    # Vietnam
    NVA = "vnnva"
    VIETNAM_US_ARMY = "vnusa"
    VIETNAM_USMC = "vnusmc"
    # Second World War
    WW2_GERMANY = "ww2ger"
    WW2_GERMANY_41 = "ww2ger41"
    WW2_SOVIETS = "ww2rus"
    WW2_SOVIETS_EARLY = "ww2rusearly"
    WW2_US = "ww2usa"
    # Andromeda
    CHINA_MOON = "CHMOON"
    POLAND_MOON = "PLMOON"


# The game's `ARMY_<name>` strings
_DISPLAY_NAMES: dict[Faction, str] = {
    Faction.BRITAIN: "British Armed Forces",
    Faction.CANADA: "Canadian Forces",
    Faction.CHINA: "People's Liberation Army",
    Faction.FRANCE: "French Forces",
    Faction.GERMANY: "German Forces",
    Faction.ISRAEL: "Israeli Defence Force",
    Faction.MEC: "Middle Eastern Coalition",
    Faction.NETHERLANDS: "Dutch Armed Forces",
    Faction.POLAND: "Polish Armed Forces",
    Faction.RUSSIA: "Russian Armed Forces",
    Faction.SYRIA: "Syrian Arab Army",
    Faction.US_ARMY: "United States Army",
    Faction.USMC: "United States Marine Corps",
    Faction.ARF: "ARF",
    Faction.HAMAS: "Hamas",
    Faction.INSURGENTS: "Insurgents",
    Faction.MILITIA: "Militia",
    Faction.SYRIAN_REBELS: "Syrian Rebels",
    Faction.TALIBAN: "Taliban",
    Faction.ARGENTINA_82: "Argentine Armed Forces",
    Faction.BRITAIN_82: "British Armed Forces",
    Faction.CHECHENS_90: "Chechnya",
    Faction.MILITIA_90: "Militia",
    Faction.RUSSIA_90: "Russian Armed Forces",
    Faction.NVA: "North Vietnamese Army",
    Faction.VIETNAM_US_ARMY: "United States Army",
    Faction.VIETNAM_USMC: "United States Marine Corps",
    Faction.WW2_GERMANY: "Wehrmacht",
    Faction.WW2_GERMANY_41: "Wehrmacht",
    Faction.WW2_SOVIETS: "Red Army",
    Faction.WW2_SOVIETS_EARLY: "Red Army",
    Faction.WW2_US: "United States Army",
    Faction.CHINA_MOON: "CH Space Force",
    Faction.POLAND_MOON: "US Space Force",
}

_BY_FOLDED: dict[str, Faction] = {f.casefold(): f for f in Faction}


def faction_name(name: str) -> str:
    """The name the game shows for a faction, e.g. "Syrian Rebels" for `fsa`.

    Takes a raw team name or a `Faction`. Ignores case, as the game does: the
    `meinsurgent_vehicles` faction writes `meinsurgent` where the others write
    `MEInsurgent`. An unlisted name comes back unchanged. Era variants share
    their modern faction's name (`GB82` and `GB` are both "British Armed
    Forces"): the map tells the era.
    """
    faction = _BY_FOLDED.get(name.casefold())
    return name if faction is None else _DISPLAY_NAMES[faction]
