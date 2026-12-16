"""Faction names as demos write them.

A layer declares its own two factions and the tracker writes them as
`ServerDetails.opfor_team` and `blufor_team` (`bf2.gameLogic.getTeamName`,
`realitytracker.py:256`). The game has no list of them, so the members are
the 34 names found across 478 layers of 26,728 demos from 2023 to 2026
(`scripts/spikes/factions.py`).
"""

from enum import StrEnum


class Faction(StrEnum):
    """A faction name, its value as the demo writes it, case included.

    A member compares equal to its raw name, so
    `details.opfor_team == Faction.TALIBAN` works without conversion. The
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
    FSA = "fsa"
    HAMAS = "HAMAS"
    IRAQI_INSURGENTS = "MEInsurgent"
    MILITIA = "CHinsurgent"
    TALIBAN = "TALIBAN"
    # Falklands 1982
    ARGENTINA_82 = "ARG82"
    BRITAIN_82 = "GB82"
    # Chechnya and the Balkans, 1990s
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
    # Andromeda (the Moon)
    CHINA_MOON = "CHMOON"
    POLAND_MOON = "PLMOON"

    @property
    def full_name(self) -> str:
        """The faction's name for people, e.g. "United States Marine Corps"."""
        return _FULL_NAMES[self]


# Player knowledge, not read from the game files. Unverified: SAF, CHinsurgent
# and CHinsurgent90 (which militia), ww2ger41, ww2rusearly and the two Moon
# factions.
_FULL_NAMES: dict[Faction, str] = {
    Faction.BRITAIN: "British Armed Forces",
    Faction.CANADA: "Canadian Forces",
    Faction.CHINA: "People's Liberation Army",
    Faction.FRANCE: "French Armed Forces",
    Faction.GERMANY: "Bundeswehr",
    Faction.ISRAEL: "Israel Defense Forces",
    Faction.MEC: "Middle Eastern Coalition",
    Faction.NETHERLANDS: "Netherlands Armed Forces",
    Faction.POLAND: "Polish Armed Forces",
    Faction.RUSSIA: "Russian Armed Forces",
    Faction.SYRIA: "Syrian Arab Army",
    Faction.US_ARMY: "United States Army",
    Faction.USMC: "United States Marine Corps",
    Faction.ARF: "African Resistance Fighters",
    Faction.FSA: "Free Syrian Army",
    Faction.HAMAS: "Hamas",
    Faction.IRAQI_INSURGENTS: "Iraqi Insurgents",
    Faction.MILITIA: "Militia",
    Faction.TALIBAN: "Taliban",
    Faction.ARGENTINA_82: "Argentine Armed Forces (1982)",
    Faction.BRITAIN_82: "British Armed Forces (1982)",
    Faction.CHECHENS_90: "Chechen Separatists (1990s)",
    Faction.MILITIA_90: "Militia (1990s)",
    Faction.RUSSIA_90: "Russian Armed Forces (1990s)",
    Faction.NVA: "North Vietnamese Army",
    Faction.VIETNAM_US_ARMY: "United States Army (Vietnam)",
    Faction.VIETNAM_USMC: "United States Marine Corps (Vietnam)",
    Faction.WW2_GERMANY: "Wehrmacht",
    Faction.WW2_GERMANY_41: "Wehrmacht (1941)",
    Faction.WW2_SOVIETS: "Red Army",
    Faction.WW2_SOVIETS_EARLY: "Red Army (early war)",
    Faction.WW2_US: "United States Army (WW2)",
    Faction.CHINA_MOON: "People's Liberation Army (Moon)",
    Faction.POLAND_MOON: "Polish Armed Forces (Moon)",
}
