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

    A member compares equal to its raw name, case included, so
    `details.opfor_team == Faction.TALIBAN` works without conversion.
    `Faction(name)` ignores case, as the game does: the `meinsurgent_vehicles`
    faction writes `meinsurgent` where the others write `MEInsurgent`. The
    message fields stay `str`: an old or custom layer can carry a name that
    is not listed, and `Faction(name)` raises `ValueError` for it.
    """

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
    # Andromeda (April Fools map)
    CHINA_MOON = "CHMOON"
    POLAND_MOON = "PLMOON"

    @classmethod
    def _missing_(cls, value: object) -> Faction | None:
        if isinstance(value, str):
            folded = value.casefold()
            for f in cls:
                if f.value.casefold() == folded:
                    return f
        return None

    @property
    def display_name(self) -> str:
        """The name the game shows for the faction, e.g. "Syrian Rebels".

        Era variants share it with their modern faction (`GB82` and `GB` are
        both "British Armed Forces"): the map tells the era.
        """
        return _DISPLAY_NAMES[self]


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
