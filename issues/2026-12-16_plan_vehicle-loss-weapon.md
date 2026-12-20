# Plan: weapon of a vehicle loss

Status: planned 2026-12-16. Picks up the backlog item "`VehicleLoss` has no weapon".

## Why

`VehicleLoss` names who destroyed a vehicle but not with what: the tracker's `VehicleDestroyed` holds only the killer id. Analyses need the weapon to:

- tell a vehicle killed by an area attack (`artillery_team<n>`, `mortar_team<n>`, `jdam_team<n>`, credited by the game to whoever set it off) from one the attacker killed himself;
- count a weapon's effect on vehicles, such as a player-built mortar's;
- tell infantry anti-tank weapons apart, and the weapons of one seat (a gunship's gun from its rockets), which the attacker's seat cannot.

## The rule

A crewed vehicle's occupants die with it, outright, in the same frame. Each of their deaths starts with a `Kill` naming an attacker and a weapon. When those `Kill`s name the vehicle's killer, their weapon is the vehicle's.

`VehicleLoss.weapon: str | None`: the weapon of the frame's `Kill`s whose victim was inside the vehicle (`vehicle.occupants`) and whose attacker is the `VehicleDestroyed` killer. `None` when:

- the vehicle was empty: nothing to take it from;
- the killer is unknown (`is_killer_known` false);
- no occupant's `Kill` names the killer;
- the tracker wrote `'?'` (`UNKNOWN_WEAPON`), as for `Down.weapon`;
- the occupants' `Kill`s disagree on the weapon. Not seen yet; a guess would be worse than none.

## Measured (2026-12-16)

One 101 min event round, 66 charged and uncharged vehicle losses:

- 40 crewed with a weapon: in every one, the occupants' downs name the same attacker as the loss. Weapons seen include tank and IFV guns, guided launchers, infantry rockets (`gbat_nlaw`, `chat_eryx`, `gblat_l2a1`), MANPADS, and a gunship's gun and rockets as separate weapons.
- 8 crewed with `'?'`: the attacker is known, the weapon is not.
- 18 empty.

So about 60% of losses get a weapon, 83% of the crewed ones.

## Implementation

- `tickets.py`, `_TicketTracer._read` already reads each frame's messages before any loss is recorded, and precomputes the frame's flag captures (`_flag_takes`). Do the same for vehicle weapons: index the frame's `Kill`s by victim slot before the message loop, so a `Kill` written before or after its `VehicleDestroyed` both count.
- `_vehicle_loss` takes that index and fills `weapon` by the rule above. `VehicleLoss` stays frozen and is built once, so pairing by identity is untouched.
- Occupants are `PlayerSnapshot`s with their slot `id`, matching `Kill.victim`.

## Tests

In `tests/test_tickets.py`, through `play`:

- a crewed vehicle destroyed with its occupant's `Kill` by the same attacker gets that weapon, whether the `Kill` comes before or after the `VehicleDestroyed`;
- an empty vehicle gets `None`;
- an occupant killed by someone else in the frame gives `None`;
- `'?'` gives `None`.

## Docs

- `docs/guides/tickets.md`: `VehicleLoss` row gains `weapon` and the rule.
- `issues/backlog.md`: drop the item.

## Consumers

Analyses that read area attacks off `Down.weapon` and `Death.down` can read `VehicleLoss.weapon` the same way. A weapon-effect count should take `weapon` first and fall back to the attacker's seat only when it is `None`, as an empty vehicle has no other clue.
