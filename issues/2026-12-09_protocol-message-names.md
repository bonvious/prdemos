---
date: 2026-12-09
status: done
---

# Message and entry naming

## Summary

prdemos wraps the PR Tracker protocol. A protocol message is one length-prefixed unit of the file: a length, a type byte and a body. For many types the spec defines the body as one or more entries and names them by entity: PLAYER_ADD "may contain one or more players", VEHICLE_UPDATE "may contain zero or more vehicles". **[known: spec text for PLAYER_ADD and VEHICLE_UPDATE; protocol-discrepancies.md, sections 1 and 3]** "Record" is the word prdemos' own docs use for one entry, not the spec's.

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

Both break the rule that one protocol message is one object, which follows from wrapping the protocol.

- **Flatten**: the parser yields each entry on its own, so a 0x10 message with 5 players yields 5 `PlayerUpdate` items. Removes the wrapper classes and the naming question, but yields a unit the protocol doesn't have. Snapshot lists (`FlagList`, `DodList`) would still need wrappers, and `read(limit=n)` would count items instead of protocol messages.
- **Plain lists**: the parser yields `list[PlayerUpdate]`. One protocol message stays one object, but the message loses its type: matching becomes `case [prdemos.PlayerUpdate(), *_]:`, and an empty list can't be classified.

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

Given up: the spec's own word for entries, and a smaller top level. After the single-entry change below, 12 entry and sub-part classes stay at the top level that nesting would have hidden.

| Type | Message now | Message after | Entry now | Entry after |
|---|---|---|---|---|
| 0x01 | `DodList` | `DodList` | `Dod` | `DodListRecord` |
| 0x10 | `PlayersUpdate` | `PlayerUpdate` | `PlayerUpdate` | `PlayerUpdateRecord` |
| 0x11 | `PlayersAdd` | `PlayerAdd` | `PlayerAdd` | `PlayerAddRecord` |
| 0x20 | `VehiclesUpdate` | `VehicleUpdate` | `VehicleUpdate` | `VehicleUpdateRecord` |
| 0x21 | `VehiclesAdd` | `VehicleAdd` | `VehicleAdd` | none, fields on the message |
| 0x30 | `FobsAdd` | `FobAdd` | `FobAdd` | none, fields on the message |
| 0x31 | `FobsRemove` | `FobRemove` | `FobRemove` | none, fields on the message |
| 0x41 | `FlagList` | `FlagList` | `Flag` | `FlagListRecord` |
| 0x60 | `RalliesAdd` | `RallyAdd` | `RallyAdd` | none, fields on the message |
| 0x70 | `CachesAdd` | `CacheAdd` | `CacheAdd` | `CacheAddRecord` |
| 0x72 | `CachesReveal` | `CacheReveal` | `CacheReveal` | `CacheRevealRecord` |
| 0x90 | `ProjsUpdate` | `ProjectileUpdate` | `ProjUpdate` | `ProjectileUpdateRecord` |
| 0x91 | `ProjsAdd` | `ProjectileAdd` | `ProjAdd` | none, fields on the message |
| 0x92 | `ProjsRemove` | `ProjectileRemove` | `ProjRemove` | none, fields on the message |
| 0xA2 | `SquadNames` | `SquadName` | `SquadName` | none, fields on the message |
| 0xA3 | `SLOrders` | `SLOrders` | `SLOrder` | `SLOrdersRecord` |

`Flag`, `Dod` and `SLOrder` never collided with a message name, but follow the same rule so that every list entry is `<Message>Record`. Sub-parts that aren't list entries of a message keep their names: `DodPoint`, `MapInfo`, `PlayerVehicle`.

Projectile types take the writer's names `PROJECTILE_UPDATE/ADD/REMOVE` in full, since 0x90-0x92 are missing from the spec. **[known: protocol-discrepancies.md, section 10]** Long names cost little here: consumers write type names far less often than field names.

### Single-entry types

Seven types hold exactly one entry in every demo file, so their fields sit directly on the message, with no list and no `Record` class: `RallyAdd(team_squad=..., position=...)`.

| Type | Spec | Writer, demo file | 2021 demo |
|---|---|---|---|
| VEHICLE_ADD | one or more | one | 48 messages, all one |
| FOB_ADD | one or more | one | 9, all one |
| FOB_REMOVE | one or more | one | 2, all one |
| RALLY_ADD | one | one | 5, all one |
| SQUAD_NAME | one | one | 32, all one |
| PROJECTILE_ADD | not in spec | one | 488, all one |
| PROJECTILE_REMOVE | not in spec | one | 483, all one |

**[known: protocol-discrepancies.md, sections 2 and 3; tested: counts from the 2021 demo, as recorded there]**

VEHICLE_ADD, FOB_ADD and FOB_REMOVE follow the writer, not the spec. The spec allows "one or more", but the writer puts one entry in each. Multi-entry messages come only from the bulk `sendAll` methods, which never reach a demo file. If the writer is changed to follow the spec and batches these, the shape chosen now decides whether upgrading prdemos breaks consumers:

- **Shape follows the spec**: these three keep a list (`VehicleAdd(vehicles=[VehicleAddRecord(...)])`). A batching writer breaks nothing and every protocol message stays one object. Today's files give one-item lists.
- **Shape follows the writer**: fields sit directly on the message, and a batched protocol message is split into one message per entry for good. Consumer code survives a batching writer, but "one protocol message, one object" gets a documented exception for these three types.

Decided: shape follows the writer. The writer is what produces demo files, and prdemos already follows it wherever it and the spec disagree (protocol-discrepancies.md). Before publishing prdemos, confirm with the PR devs that the writer won't start batching these types. If it will, switching to the spec's shape before the first release costs no consumers.

Fallback: entries carry no count or separator, and the protocol message's length fixes where the body ends. If bytes remain after one entry, the parser reads the next entry and yields it as a separate message of the same type, so a body with three entries yields three messages. Neither the spec nor the writer produces this in demo files. It is a best-effort fallback with no guarantee: it assumes the extra bytes are well-formed entries, which nothing confirms, and consumers shouldn't rely on it. It is the one case where a protocol message yields more than one object, so yielded message counts can exceed protocol message counts, and `read(limit=n)` can stop between messages split from one protocol message.

### Tickets

The protocol has two message types with the same layout, 0x52 TICKETS_TEAM1 and 0x53 TICKETS_TEAM2, one per team. Each body is one int16 ticket count. **[known: from the code; protocol-discrepancies.md]** Today prdemos parses both into one `Tickets(team, tickets)` class.

Decided: three classes. Each type byte gets its own class with its protocol name, and a shared base lets consumers match both at once.

```python
@dataclass(slots=True)
class Tickets:
    team: ClassVar[int]
    tickets: int


@dataclass(slots=True)
class TicketsTeam1(Tickets):
    team: ClassVar[int] = 1


@dataclass(slots=True)
class TicketsTeam2(Tickets):
    team: ClassVar[int] = 2
```

- The parser yields `TicketsTeam1` for 0x52 and `TicketsTeam2` for 0x53.
- `case prdemos.Tickets(team=t, tickets=n):` matches both, because a class pattern matches subclasses, and `team` works as a keyword in the pattern although it is a class constant. `case prdemos.TicketsTeam1(tickets=n):` matches team 1 only. **[tested: on Python 3.14 with slots dataclasses]**
- `team` is not stored on instances: the repr is `TicketsTeam1(tickets=200)`, and a team 1 count never equals a team 2 count.
- `Tickets` is a base for matching only and is never yielded. Built directly it has no `team`, so the docs say not to.

This keeps the protocol's types and adds a usable view on top, the same way prdemos decodes packed bytes into `TeamSquad`.

## Costs

Every combination except plurals breaks consumers, and silently so in one direction: `prdemos.PlayerUpdate` names an entry now and would name a message after the change. Code matching on `PlayersUpdate` fails loudly with an `AttributeError`, but code using `PlayerUpdate` as an entry keeps running with a different meaning. Every affected class, the parser functions that build them, the tests and the docs get renamed.
