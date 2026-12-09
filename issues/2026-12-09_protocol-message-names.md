---
date: 2026-12-09
status: accepted
---

# Message and entry naming

## Summary

prdemos wraps the PR Tracker protocol. A protocol message is one frame: a length, a type byte and a body. For many types the spec defines the body as one or more entries and names them by entity: PLAYER_ADD "may contain one or more players", VEHICLE_UPDATE "may contain zero or more vehicles". **[known: spec text for PLAYER_ADD and VEHICLE_UPDATE; protocol-discrepancies.md, sections 1 and 3]** "Record" is the word prdemos' own docs use for one entry, not the spec's.

In 13 types the protocol's message name sits on the entry class, and the message class has a plural made up by prdemos. **[known: from the code]**

| Type | Message class | Entry class |
|---|---|---|
| 0x10 | `PlayersUpdate` | `PlayerUpdate` |
| 0x11 | `PlayersAdd` | `PlayerAdd` |
| 0x20 | `VehiclesUpdate` | `VehicleUpdate` |
| 0x21 | `VehiclesAdd` | `VehicleAdd` |
| 0x30 | `FobsAdd` | `FobAdd` |
| 0x31 | `FobsRemove` | `FobRemove` |
| 0x60 | `RalliesAdd` | `RallyAdd` |
| 0x70 | `CachesAdd` | `CacheAdd` |
| 0x72 | `CachesReveal` | `CacheReveal` |
| 0x90 | `ProjsUpdate` | `ProjUpdate` |
| 0x91 | `ProjsAdd` | `ProjAdd` |
| 0x92 | `ProjsRemove` | `ProjRemove` |
| 0xA2 | `SquadNames` | `SquadName` |

The other entry classes already have names that aren't message names: `MapInfo`, `Dod`, `DodPoint`, `PlayerVehicle`, `Flag`, `SLOrder`, and the shared `Position` and `TeamSquad`. Their messages (`ServerDetails`, `DodList`, `FlagList`, `SLOrders`) carry protocol names. **[known: from the code]**

Message and entry names in the table differ by one letter and share one namespace. `case prdemos.PlayerUpdate():` in a loop over `prdemos.read()` never matches and raises no error, because the parser only yields messages. basedpyright reports such a pattern as never matching, but only in code that runs a type checker. **[known: from the code and basedpyright's unreachable-pattern check]**

## What an entry is

An entry is one item in a message's body. It describes an entity but isn't the entity: a `PlayerUpdate` entry holds only the fields that changed for one player, with `id` always set and the rest `None` unless changed. A `FobRemove` entry holds only an id. **[known: from the code]**

## Options

The choice has two independent parts: what the entry class is called, and where it lives.

### Entry name

**Made-up plurals.** Messages keep the plurals (`PlayersUpdate`), entries keep the protocol names (`PlayerUpdate`).

- No breaking change. Plurals read naturally: a `PlayersUpdate` holds players.
- The protocol's message names sit on the entry classes, so code and spec use the same word for different things.
- The one-letter pairs and the silent never-matching `case` stay.

**`Record`.** Messages take the protocol names, entries are called records.

- Message classes match the protocol 1:1.
- Says only "one entry of this message", which is exactly what the class holds.
- Not the spec's word: "record" comes from prdemos' own docs.

**Entity noun.** Messages take the protocol names, entries are named by entity (`Player`, `Vehicle`).

- Message classes match the protocol 1:1.
- Follows the spec's wording ("one or more players", "zero or more vehicles") and the existing field names (`players`, `vehicles`).
- Loose in the same way the spec is: a `PlayerUpdate` entry holds only changed fields, and a `FobRemove` entry is only an id, not a whole player or FOB.

### Placement

**Flat.** The entry class is a top-level name in `prdemos`.

- Plain module-level dataclasses, as today.
- Every entry type is a top-level name, sorted next to its message in autocomplete.

**Nested.** The entry class is defined inside its message class.

- The top level holds only messages, shared entries and functions: 19 fewer names than flat.
- A nested class is not a dataclass field, so instances, equality, slots and repr stay the same. On Python 3.14, `players: list[Player]` resolves inside the class body, and dotted names work in patterns. **[tested: a nested dataclass on Python 3.14 has only the annotated field, and a nested pattern matched]**
- Definitions nest up to three levels deep (`PlayerUpdate.Player.Vehicle`).
- An entry used by several messages can't nest. Today only `Position` (9 owners) and `TeamSquad` (4 owners) are shared, and they stay flat with any option. **[tested: from the type hints of all classes]**

### Combinations

| Entry name | Flat | Nested |
|---|---|---|
| Made-up plurals | `PlayersUpdate` + `PlayerUpdate` (today) | doesn't apply: the message keeps the plural |
| `Record` | `PlayerUpdate` + `PlayerUpdateRecord` | `PlayerUpdate` + `PlayerUpdate.Record` |
| Entity noun | `PlayerUpdatePlayer` reads badly, and a plain `Player` clashes between PLAYER_ADD and PLAYER_UPDATE | `PlayerUpdate` + `PlayerUpdate.Player` |

That leaves four workable combinations: plurals flat, `Record` flat, `Record` nested and entity noun nested. Flat and nested `Record` names have the same length (`prdemos.PlayerUpdateRecord`, `prdemos.PlayerUpdate.Record`).

### Other shapes considered

Both break the rule that one frame is one object, which follows from wrapping the protocol.

- **Flatten**: the parser yields each entry on its own, so a 0x10 message with 5 players yields 5 `PlayerUpdate` items. Removes the wrapper classes and the naming question, but yields a unit the protocol doesn't have. Snapshot lists (`FlagList`, `DodList`) would still need wrappers, and `read(limit=n)` would count items instead of frames.
- **Plain lists**: the parser yields `list[PlayerUpdate]`. One frame stays one object, but the message loses its type: matching becomes `case [prdemos.PlayerUpdate(), *_]:`, and an empty list can't be classified.

## Decision

Flat, with a `Record` suffix. Messages take the protocol names, and each entry class is the message name plus `Record`, defined at the top level next to its message.

```python
@dataclass(slots=True)
class PlayerUpdateRecord:
    id: int
    health: int | None = None
    ...


@dataclass(slots=True)
class PlayerUpdate:
    players: list[PlayerUpdateRecord]
```

Reasons, compared with nested entity nouns:

- **Accurate**: `Record` says "one entry of this message", which is what the class holds. Entity nouns read as more than an update or removal entry contains.
- **Python convention**: `ast` solves the same problem flat, with the parent name plus a role word: `With` holds `withitem`, `Match` holds `match_case`. Nested classes are rare for data types.
- **Unique names**: every class name appears once, so grep and tracebacks never show several classes called `Player`.
- **Sub-parts keep their names**: `PlayerVehicle` stays as it is, instead of becoming `PlayerUpdate.Player.Vehicle`.
- **The spec's wording matters less than it seems**: consumers rarely write entry class names, since they reach entries through fields like `m.players`. The protocol vocabulary they use is the message names, and this option gets those right.

Given up: the spec's own word for entries, and 19 fewer top-level names.

| Type | Message now | Message after | Entry now | Entry after |
|---|---|---|---|---|
| 0x10 | `PlayersUpdate` | `PlayerUpdate` | `PlayerUpdate` | `PlayerUpdateRecord` |
| 0x11 | `PlayersAdd` | `PlayerAdd` | `PlayerAdd` | `PlayerAddRecord` |
| 0x20 | `VehiclesUpdate` | `VehicleUpdate` | `VehicleUpdate` | `VehicleUpdateRecord` |
| 0x21 | `VehiclesAdd` | `VehicleAdd` | `VehicleAdd` | `VehicleAddRecord` |
| 0x30 | `FobsAdd` | `FobAdd` | `FobAdd` | `FobAddRecord` |
| 0x31 | `FobsRemove` | `FobRemove` | `FobRemove` | `FobRemoveRecord` |
| 0x60 | `RalliesAdd` | `RallyAdd` | `RallyAdd` | `RallyAddRecord` |
| 0x70 | `CachesAdd` | `CacheAdd` | `CacheAdd` | `CacheAddRecord` |
| 0x72 | `CachesReveal` | `CacheReveal` | `CacheReveal` | `CacheRevealRecord` |
| 0x90 | `ProjsUpdate` | `ProjUpdate` | `ProjUpdate` | `ProjUpdateRecord` |
| 0x91 | `ProjsAdd` | `ProjAdd` | `ProjAdd` | `ProjAddRecord` |
| 0x92 | `ProjsRemove` | `ProjRemove` | `ProjRemove` | `ProjRemoveRecord` |
| 0xA2 | `SquadNames` | `SquadName` | `SquadName` | `SquadNameRecord` |

The table keeps `Proj*` and a list for RALLY_ADD and SQUAD_NAME. Both change if the related decisions below go the other way.

## Open questions

- **Entries that already have their own names**: `Flag` (in `FlagList`), `Dod` (in `DodList`) and `SLOrder` (in `SLOrders`) don't collide with a message name. Rename them to `FlagListRecord`, `DodListRecord` and `SLOrdersRecord` for one consistent rule, or keep them?

## Related decisions

These apply to every combination except plurals.

- **Single-entry types**: the spec defines RALLY_ADD and SQUAD_NAME as holding exactly one entry. Their fields could sit directly on the message with no list. Today prdemos loops over them. **[known: protocol-discrepancies.md, section 3]**
- **Projectile names**: 0x90-0x92 are missing from the spec. The writer calls them `PROJECTILE_UPDATE/ADD/REMOVE`, prdemos shortens to `Proj*`. **[known: protocol-discrepancies.md, section 10]**
- **Tickets**: the protocol has two message types, 0x52 and 0x53, one per team. prdemos parses both into one `Tickets` class (`parse_tickets_team1` and `parse_tickets_team2`). **[known: from the code]**

## Costs

Every combination except plurals breaks consumers, and silently so in one direction: `prdemos.PlayerUpdate` names an entry now and would name a message after the change. Code matching on `PlayersUpdate` fails loudly with an `AttributeError`, but code using `PlayerUpdate` as an entry keeps running with a different meaning. Every affected class, the parser functions that build them, the tests and the docs get renamed.
