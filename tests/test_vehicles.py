"""Vehicle types and ticket costs, with templates seen in real demos."""

import pytest

import prdemos as prd
from prdemos import VehicleType


@pytest.mark.parametrize(
    ("template", "kind", "cost"),
    [
        ("us_tnk_m4a3_75mm_dwg", VehicleType.ARMOR, -10),
        ("ru_ahe_havoc", VehicleType.HELI_ATTACK, -10),
        ("us_the_uh1n_m240d", VehicleType.HELI, -5),
        ("ru_apc_btr80", VehicleType.APC, -5),
        ("ger_apc_251c", VehicleType.AFV, -2),
        ("us_shp_lcvp_logi", VehicleType.TRANSPORT, -2),  # Higgins boat
        ("boat_rib_gpmg_m240b", VehicleType.FREE, 0),
        ("deployable_tow", VehicleType.STATIC, 0),
        ("parachute", VehicleType.UNKNOWN, 0),
    ],
)
def test_real_templates(template: str, kind: VehicleType, cost: int) -> None:
    assert prd.vehicle_type(template) == kind
    assert prd.ticket_cost(template) == cost


def test_first_match_wins_in_the_games_order() -> None:
    # The specific entry before the general one decides
    assert prd.vehicle_type("ru_apc_mtlb_30mm") == VehicleType.APC
    assert prd.vehicle_type("ru_apc_mtlb") == VehicleType.APC
    assert prd.vehicle_type("us_ifv_scimitar") == VehicleType.APC
    # The game lists `_apc_m113` first, so its logistics variant is never ALC
    assert prd.vehicle_type("us_apc_m113_logistics") == VehicleType.AFV


def test_template_case_is_ignored() -> None:
    assert prd.ticket_cost("US_TNK_M1A2") == -10
