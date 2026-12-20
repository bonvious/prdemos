"""Vehicle types and ticket costs, as the game works them out.

Ported from the game's Python: the type map is `vehicleTypeMap` in
`realityconstants.py` and the costs are `C['TICKETS']` in
`realityconfig_public.py`. The game charges a destroyed vehicle's team by
the type of its root template (`onVehicleDestroyedTicket`,
`realitygamemode.py:212`); the tracker's `VehicleAdd.name` is that root
template, lowercased. Servers with custom ticket costs are not supported.
"""

from enum import StrEnum, auto


class VehicleType(StrEnum):
    """The game's vehicle types (`VEHICLE_TYPE_*`, `realityconstants.py`)."""

    UNKNOWN = auto()
    ARMOR = auto()
    AAV = auto()
    APC = auto()
    IFV = auto()
    JET = auto()
    HELI = auto()
    HELI_ATTACK = auto()
    TRANSPORT = auto()
    RECON = auto()
    STATIC = auto()
    SOLDIER = auto()
    ASSET = auto()
    SHIP = auto()
    TURBOPROP = auto()
    AFV = auto()
    ALC = auto()
    UAV = auto()
    FREE = auto()


# Substring of the template name -> type. The first match wins, so the order
# is the game's. Some entries can never match because a shorter one comes
# first; they are kept as the game has them: `_jet_il2m` (after `_jet_il2`),
# `_apc_m113_logistics` (after `_apc_m113`, so it is AFV, not ALC) and
# `_jep_brdm2` (after `_jep_`).
_TYPE_MAP: tuple[tuple[str, VehicleType], ...] = (
    ("cargoship_atlantic_conveyor", VehicleType.SHIP),
    ("_fri_type21", VehicleType.SHIP),
    ("_jet_a1h", VehicleType.TURBOPROP),
    ("_jet_bf109g6", VehicleType.TURBOPROP),
    ("_jet_p51d", VehicleType.TURBOPROP),
    ("_jet_i16", VehicleType.TURBOPROP),
    ("_jet_il2", VehicleType.TURBOPROP),
    ("_jet_il2m", VehicleType.TURBOPROP),
    ("_jet_la5fn", VehicleType.TURBOPROP),
    ("_atm_technical", VehicleType.APC),
    ("_apc_mtlb_30mm", VehicleType.APC),
    ("_apc_fuchs", VehicleType.AFV),
    ("_apc_mtlb", VehicleType.APC),
    ("_apc_boragh", VehicleType.AFV),
    ("_apc_m113", VehicleType.AFV),
    ("_apc_m3", VehicleType.AFV),
    ("_apc_m113_logistics", VehicleType.ALC),
    ("_apc_mtplb", VehicleType.ALC),
    ("_apc_acav", VehicleType.AFV),
    ("_apc_ypr50", VehicleType.AFV),
    ("_apc_vab", VehicleType.AFV),
    ("_apc_wz551a", VehicleType.AFV),
    ("_apc_251c", VehicleType.AFV),
    ("_ifv_scimitar", VehicleType.APC),
    ("_ifv_scorpion", VehicleType.APC),
    ("_ifv_coyote", VehicleType.APC),
    ("_jep_vn3", VehicleType.APC),
    ("_jep_fennek", VehicleType.APC),
    ("_shp_pbr", VehicleType.APC),
    ("_tnk_", VehicleType.ARMOR),
    ("_aav_", VehicleType.AAV),
    ("_apc_", VehicleType.APC),
    ("_ifv_", VehicleType.IFV),
    ("_atm_", VehicleType.IFV),
    ("_jet_", VehicleType.JET),
    ("_the_", VehicleType.HELI),
    ("_ahe_", VehicleType.HELI_ATTACK),
    ("_jep_", VehicleType.TRANSPORT),
    ("_jep_brdm2", VehicleType.TRANSPORT),
    ("_trk_", VehicleType.TRANSPORT),
    ("_civ_", VehicleType.TRANSPORT),
    ("_bik_", VehicleType.TRANSPORT),
    ("_shp_", VehicleType.TRANSPORT),
    ("boat", VehicleType.FREE),
    ("soldier", VehicleType.SOLDIER),
    ("commandpost", VehicleType.ASSET),
    ("rallypoint", VehicleType.ASSET),
    ("firebase", VehicleType.ASSET),
    ("bunker", VehicleType.ASSET),
    ("hideout", VehicleType.ASSET),
    ("acv", VehicleType.ASSET),
    ("ru_ship_andreev_lpd_atc", VehicleType.ASSET),
    ("deployable", VehicleType.STATIC),
    ("ats", VehicleType.STATIC),
    ("bipod", VehicleType.STATIC),
    ("hmg", VehicleType.STATIC),
    ("djigit", VehicleType.STATIC),
    ("stinger", VehicleType.STATIC),
    ("zis", VehicleType.STATIC),
    ("zpu", VehicleType.STATIC),
    ("uav", VehicleType.UAV),
)

# Type -> ticket change on its loss. Types not listed cost nothing: the game
# skips them (unknown, static, asset, UAV). RECON is listed though no template
# maps to it.
_TICKETS: dict[VehicleType, int] = {
    VehicleType.ARMOR: -10,
    VehicleType.IFV: -10,
    VehicleType.JET: -10,
    VehicleType.HELI_ATTACK: -10,
    VehicleType.TURBOPROP: -7,
    VehicleType.SHIP: -50,
    VehicleType.HELI: -5,
    VehicleType.RECON: -5,
    VehicleType.AAV: -5,
    VehicleType.APC: -5,
    VehicleType.AFV: -2,
    VehicleType.ALC: -2,
    VehicleType.TRANSPORT: -2,
    VehicleType.SOLDIER: -1,
    VehicleType.FREE: 0,
}


def vehicle_type(template: str) -> VehicleType:
    """The game's type of a root vehicle template (`getVehicleType`).

    Takes the name as `VehicleAdd.name` writes it; case is ignored. The first substring
    of the name found in the game's type map wins, in the game's order, so a few entries
    never match (`_apc_m113_logistics` is AFV). `UNKNOWN` when nothing matches, as for
    parachutes.
    """
    name = template.lower()
    return next((t for s, t in _TYPE_MAP if s in name), VehicleType.UNKNOWN)


def ticket_cost(template: str) -> int:
    """The ticket change the game makes when a vehicle of this template is lost.

    Signed like `tickets.Entry.delta`: -10 for a tank, -2 for a truck. 0 for the types
    the game charges nothing for: unknown, static (deployables), asset, UAV and free
    boats. Applies to a vehicle not already a wreck, which costs nothing whatever its
    type. Costs are the public server config's; servers with custom ticket costs are not
    supported.
    """
    return _TICKETS.get(vehicle_type(template), 0)
