# Vehicles

The game's vehicle types and ticket costs, ported from its Python so lookups match what the game does. Game rules: `docs/tickets.md`, Vehicle ticket costs.

```python
import prdemos as prd

prd.vehicle_type("us_tnk_m4a3_75mm_dwg")  # VehicleType.ARMOR
prd.ticket_cost("us_tnk_m4a3_75mm_dwg")  # -10
prd.ticket_cost("deployable_tow")  # 0
```

## vehicle_type(template)

The game's `VehicleType` of a root vehicle template, as `VehicleAdd.name` writes it. The first substring of the name found in the game's type map wins, in the game's order, so a few entries never match (`_apc_m113_logistics` is AFV). `VehicleType.UNKNOWN` when nothing matches, as for parachutes. Case is ignored.

## ticket_cost(template)

The ticket change the game makes when a vehicle of this template is lost, signed like `tickets.Entry.delta`: -10 for a tank, -2 for a truck. 0 for types the game charges nothing for: unknown, static (deployables), asset, UAV and free boats. A wreck costs nothing whatever its type. Costs are the public server config's; servers with custom ticket costs are not supported.

## VehicleType

A `StrEnum` of the game's `VEHICLE_TYPE_*` constants: `ARMOR`, `IFV`, `APC`, `AFV`, `AAV`, `ALC`, `TRANSPORT`, `RECON`, `HELI`, `HELI_ATTACK`, `JET`, `TURBOPROP`, `SHIP`, `STATIC`, `ASSET`, `SOLDIER`, `UAV`, `FREE`, `UNKNOWN`.
