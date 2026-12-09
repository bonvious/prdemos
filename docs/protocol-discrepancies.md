# Protocol vs Realitytracker Discrepancies

Differences and ambiguities between the official [PR Tracker protocol spec](https://docs.google.com/spreadsheets/d/1ArciEg1rkG_MHzSYWphje1s071a6kD2ojuD58nVmwAE/edit) and the realitytracker JavaScript implementation (`realitytracker/js/parser.js`).

Items marked **Q** need clarification from the developer.
Items marked **RT-only** are in realitytracker but not in the protocol spec.

---

## 1. Multiplicity Conflicts (single vs loop)

These messages disagree on whether a single message can contain one record or many.

| Message | Protocol says | Realitytracker does | Notes |
|---------|--------------|-------------------|-------|
| PLAYER_REMOVE (0x12) | "One player maximum" | Loops `while (pos != length)` | **Resolved**: Writer always sends `struct.pack('<B', p.index)` - one byte, one player. Loop is harmless but unnecessary. |
| VEHICLE_ADD (0x21) | "May contain one or more" | Reads single (no loop) | **Resolved**: `newVehicle()` writes single; `sendAll()` packs all vehicles in a loop. Multiple records confirmed possible. RT parser is buggy - drops vehicles after the first on initial sync. |
| RALLY_ADD (0x60) | "Contains only one rally." | Loops `while (pos != length)` | **Resolved**: `addRally()` writes single; `sendAll()` packs all rallies. Multiple records possible. Protocol note describes incremental updates only. RT loop is correct. |
| SQUAD_NAME (0xA2) | "always one per message" | Loops `while (pos != length)` | **Resolved**: `newSquad()` writes single; `sendAll()` packs all squad names. Multiple confirmed in real demos. RT loop is correct. |
| CACHE_REMOVE (0x71) | "Maximum one per message" | Loops `while (pos != length)` | **Resolved**: `cacheDestroyed()` writes `struct.pack('<B', cache.index)` - single byte. Protocol is correct. RT loop is harmless. |

**Resolved**: Protocol multiplicity notes describe incremental event messages only.
`sendAll()` (sent on round start or new client connect) packs multiple records per
message for VEHICLE_ADD, RALLY_ADD, SQUAD_NAME. Parsers must loop all three.
PLAYER_REMOVE and CACHE_REMOVE are event-only (no bulk send path) - single is safe.

---

## 2. Type Signedness Mismatches

The protocol specifies one signedness, realitytracker reads another.

| Message | Field | Protocol type | RT reads as | Writer packs as | Verdict |
|---------|-------|--------------|-------------|-----------------|---------|
| TICK (0xF1) | tick delta | "Byte" (unsigned) | `getInt8` (signed) | `struct.pack('<B', delta)` uint8, capped at 255 | **Protocol correct. RT is wrong** - delta 128-255 would read as negative. prdemos uses uint8 = correct. |
| SERVERDETAILS | Max Players | "Byte" (unsigned) | `getInt8` (signed) | `struct.pack('<B', cls.maxPlayers)` uint8 | Max 100 in PR, no practical issue either way. |
| SERVERDETAILS | Opfor/Blufor tickets | "uint16" (unsigned) | `getInt16` (signed) | `struct.pack('<H', ...)` uint16 | **Resolved**: developer confirmed writer uses int16. Spec was wrong. (Note: `updateTickets` sends int16 `struct.pack('<h', remaining)` which can be negative - signed on wire.) |
| PLAYER_UPDATE | Health | "Byte" (unsigned) | `getInt8` (signed) | `struct.pack('<b', int(self.health))` int8 | **RT correct, Protocol wrong**. Writer explicitly uses signed byte. Value -2 used for "invalid state" (health out of [0,100] range). |
| PLAYER_UPDATE | Vehicle Seat number | "Byte" (unsigned) | `getInt8` (signed) | `struct.pack('<B', self.vehicleslot)` uint8 | Range [0-2], no practical issue either way. |

---

## 3. PLAYER_UPDATE isJoining (flag 0x1000) - Ignored

- **Protocol**: "isJoining (True until player first spawns)", bool, 1 byte
- **Realitytracker**: Reads 1 byte but throws it away with `pos++` and a comment:
  `//This will be removed next protocol version`

Additionally, when isAlive becomes true, realitytracker force-sets `Player.isJoining = false`
regardless of the isJoining field.

**Resolved**: Developer says isJoining is redundant (Jul 2017): "Just set a player's
isJoining to false the moment he spawns, does same exact thing." Still on the wire
but safe to ignore - RT's approach of tracking first isAlive=true is equivalent.

---

## 4. SERVERDETAILS - Mapsize Optionality

- **Protocol**: Lists Mapsize (Float, 4 bytes) as field 15 with no "optional" note
- **Realitytracker**: Treats it as optional with an early-return guard:
  ```js
  if (pos == FullMessage.byteLength) return
  // ...reads MapSize...
  ```
  Comment: `//Version Oct 2018 - added mapsize in file`

**Q**: Is Mapsize present in all demo files from version 3+? Or only from a certain date?
Realitytracker guards against its absence, suggesting older v3 demos lack it.

**Note**: go-prdemo reads Mapsize unconditionally (no guard). If CAS-ual-TY knows
the current writer always emits it, the guard is only needed for pre-Oct-2018
historical demos.

### Additional ServerDetails fields (from CAS-ual-TY, has writer access)

CAS-ual-TY comments on the protocol spec mention extra fields after MapSize.
Two different descriptions exist - see "Unconfirmed: ServerDetails JSON Extension"
section below for the latest (a JSON string blob, resolved May 2025).

An earlier comment lists individual typed fields (server_type String,
round_start_time_utc int, chat_enable/chat_team/chat_squad bools) - this may
be an earlier proposal superseded by the JSON approach.

---

## 5. SERVERDETAILS - tickets1/tickets2 Team Assignment

The protocol labels them "Opfor tickets" and "Blufor tickets" (rows 13-14).
The Tickets messages are TICKETS_TEAM1 (0x52) and TICKETS_TEAM2 (0x53).

- Realitytracker stores ServerDetails tickets as `tickets1` / `tickets2` (positional)
  and TICKETS_TEAM1 also writes to `tickets1`.

**Resolved**: Developer confirmed (Jul 2017): "opfor is actually 1 in the engine"
and opfor comes before blufor on the wire. So: opfor = team 1, blufor = team 2,
wire order is opfor first for both team names and tickets.

**Supported by CasualStats** (https://cas-ual-ty.github.io/PR-Stats/): Map pages list
factions as `faction1 / faction2` alongside "Team 1 Wins" / "Team 2 Wins" columns.
E.g. Vung Ro shows `vnnva / vnusmc` - Team 1 = NVA (opfor), Team 2 = USMC (blufor).
Consistent with opfor = team 1, blufor = team 2.

**Realitytracker viewer colors**: Team 1 (opfor) = **Red** (`#FF0000`), Team 2 (blufor) =
**Blue** (`#0040FF`). Defined in `canvas.js` as `Style_RedTeam` / `Style_BlueTeam`, indexed
by `team - 1`. Note: `main.js` squad color arrays have backwards variable names again -
`opSquadColors` starts with blue, `bluSquadColors` starts with red - but the rendering
pipeline resolves correctly via the team index.

**Writer variable naming is backwards** (confirmed from realitytracker.py source):
```python
BLUFOR = 1   # misleading - this is actually opfor in PR
OPFOR  = 2   # misleading - this is actually blufor in PR

cls.teamnameBlu = bf2.gameLogic.getTeamName(BLUFOR)  # = opfor team name (e.g. Russia)
cls.teamnameOp  = bf2.gameLogic.getTeamName(OPFOR)   # = blufor team name (e.g. USA)

# Wire order in ServerDetails header:
message += cls.teamnameBlu + '\x00' + cls.teamnameOp + '\x00'
# → opfor name first, blufor name second
```
The variable names are backwards relative to what they hold. Wire order is still
opfor-first. Parsers must read first string as opfor, second as blufor.

---

## 6. Team+Squad Byte - Bit Extraction Inconsistency in RT

Protocol describes the Team+Squad byte for Rally, SquadName, and SLOrders as:
"Left bit is Team (0 for team 1, 1 for team 2), rest is Squad number."

Realitytracker is inconsistent in how it extracts the squad number:

| Message | RT code | Effective bits |
|---------|---------|---------------|
| Rally/SLOrder | `TeamSquad % 128` | 7 bits (0-127) |
| SquadName | `teamsquad & 0x0F` | 4 bits (0-15) |

**Resolved from writer**: All messages use the same encoding: `(team-1) * 128 + squad`
(e.g. `addRally`, `newSquad`, `serializeRally`, `delRally`). Squad is bits 0-6 (low 7 bits,
mask `& 0x7F` or `% 128`). RT's `& 0x0F` for SquadName is technically incorrect but
works in practice (PR max 9 squads ≤ 15). Use `% 128` / `& 0x7F` as canonical.

---

## 7. Undocumented Message Types

These exist in realitytracker's `MESSAGETYPE` enum but have no protocol spec sheet:

| Type | Name | RT handler | Notes |
|------|------|-----------|-------|
| 0x80 | MARKER_ADD | `unknownMessage` | Acknowledged, not implemented |
| 0x81 | MARKER_REMOVE | `unknownMessage` | Acknowledged, not implemented |
| 0x90 | PROJ_UPDATE | `ProjUpdate` | Fully implemented, loops, format: uint16 id + int16 rot + 3x int16 pos |
| 0x91 | PROJ_ADD | `ProjAdd` | Fully implemented, single, format: uint16 id + byte playerid + byte type + string template + int16 rot + 3x int16 pos |
| 0x92 | PROJ_REMOVE | `ProjRemoved` | Fully implemented, single, uint16 id |
| 0xFD | PRIVATEMESSAGE | (none) | Defined but no handler |
| 0xFE | ERRORMESSAGE | (none) | Defined but no handler |

**Q**: Can we get protocol sheets for PROJ_ADD/UPDATE/REMOVE? They're critical for
mortar/artillery tracking. Also: what are MARKER, PRIVATEMESSAGE, ERRORMESSAGE?

---

## 8. PROJ_ADD - Single vs Multi

- Realitytracker reads PROJ_ADD as **single** (no loop)
- Realitytracker reads PROJ_REMOVE as **single** (no loop, just `getUint16(pos,true)`)
- PROJ_UPDATE **loops** `while (pos != length)`

**Q**: Can PROJ_ADD or PROJ_REMOVE contain multiple records?

**Note**: go-prdemo (CAS-ual-TY, has server licence / writer access) also reads
PROJ_ADD and PROJ_REMOVE as single, matching RT. Only PROJ_UPDATE has a slice type.
This is two independent implementations agreeing on single - prdemos may be wrong
to loop all three.

---

## 9. DODLIST - Team Value Range and Multiplicity

- **Protocol**: Team field is "Byte", values "(0,1,2)"
- Team 0 is valid (neutral/unowned DOD areas)

**Q**: When is team=0 used? Is it for map boundaries that apply to both teams?

**Multiplicity**: Protocol doesn't specify. Both realitytracker (`while (pos != length)`
loop, pushes to `currentDODList` array) and go-prdemo (`DoDs []DoD` slice type) read
multiple records per message. Confirmed with real demo data: test fixture has 3 DoD
records in one message. prdemos fixed to loop.

---

## 10. ROUNDEND (0xF0) Handler Difference

- **Protocol**: "No extra data in this message"
- **Realitytracker**: Maps to `Stop` function (not `roundEnd`). The message handler
  registered is actually the main `Stop` function (line 1968), not the `roundEnd` function
  defined at line 1425. The `roundEnd` function exists but is unused - minor RT code issue.

---

## 11. Projectile Message Reordering in RT

Realitytracker reorders projectile messages during initial parse (parser.js:1811-1819):
```js
if (messageType == MESSAGETYPE.PROJ_UPDATE || ...)
    this.messages.splice(this._lasttickIndex, 0, message);
```

This inserts projectile messages *before* the preceding TICK message for interpolation
purposes. This is a display optimization and not relevant to data parsing, but worth
knowing - the actual wire order differs from RT's internal message order.

---

## Unconfirmed: ServerDetails JSON Extension

From CAS-ual-TY's comments on the protocol spec (Jun-Jul 2024, resolved May 2025):

After MapSize, the writer may append a **null-terminated JSON string** containing:
- `type` (string): "public" / "private" / "local" / "coop"
- `licenseKeyHash` (string): sha1 of server license key, null if type is not "public"
- `briefingTime` (added Jan 2025)

Not confirmed on the wire - tested v3 demos from Jan 2026 (Alliance EU server)
and found zero bytes remaining after MapSize. Either the server hadn't updated
or the feature is not yet deployed. Parse with a guard if present.

---

## Summary: What prdemos Does Today

| Issue | prdemos choice | Matches | Notes |
|-------|---------------|---------|-------|
| PLAYER_REMOVE | Single | Protocol | Writer confirmed single |
| VEHICLE_ADD | Loop | Protocol | Writer confirmed multi possible in sendAll |
| RALLY_ADD | Single | Protocol | **Wrong**: sendAll packs multiple - should loop |
| SQUAD_NAME | Loop | Realitytracker | Writer confirmed multi in sendAll |
| CACHE_REMOVE | Single | Protocol | Writer confirmed single |
| TICK delta | uint8 | Protocol | Writer confirmed uint8, capped at 255 |
| Health (player) | int8 | Realitytracker | Writer confirmed int8; -2 used for invalid state |
| Mapsize | Guarded (`None` if absent) | Realitytracker (guarded) | |
| isJoining | Read and use | Protocol | |
| Team+Squad | `& 0x0F` (4 bits) | RT SquadName | **Wrong**: writer uses low 7 bits - should use `% 128` |
| DOD_LIST | Loop | Both (RT and go-prdemo) | |
| Projectiles | All loop | Neither (RT: add/remove single, update loops) | |
