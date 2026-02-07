"""Vehicle ticket costs based on template name patterns."""

# Prefix -> ticket cost (checked in order)
TICKET_COST_PATTERNS = [
    ("_ahe_", 10),   # attack helicopters
    ("_the_", 5),    # transport helicopters
    ("_apc_", 5),    # APCs
    ("_trk_", 2),    # trucks
    ("_rib_", 0),    # boats
    ("deployable_", 0),
    ("static_", 0),
]


def get_ticket_cost(vehicle_name: str) -> int:
    """Get ticket cost for a vehicle by template name."""
    for pattern, cost in TICKET_COST_PATTERNS:
        if pattern in vehicle_name:
            return cost
    return 0  # unknown = 0
