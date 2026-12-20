# Protocol Spec vs Demo Writer

Where the official [PR Tracker protocol spec](https://docs.google.com/spreadsheets/d/1ArciEg1rkG_MHzSYWphje1s071a6kD2ojuD58nVmwAE/edit) is wrong, incomplete or ambiguous compared to what the game server actually writes into `.PRdemo` files.

The ground truth is the server-side demo writer, the decompiled `realitytracker.py` (game path `mods/pr/python/game/realitytracker.py`). Its header says it was compiled 2024-05-11 (line 5) and it writes `PROTOCOL_VERSION = 3` (line 6). All line numbers below refer to that file unless another file is named. Demos written by other server builds may differ, and this doc cannot tell how. prdemos follows the writer.

Naming trap: "realitytracker" is also the name of a separate JavaScript demo viewer (`realitytracker/js/parser.js`). This doc calls that one "the JS viewer" and the Python file "the writer".

Tests mentioned below were run against `tests/fixtures/small.PRdemo` (recorded January 2026) and a full 2021 demo (kashan_desert, gpm_cq, layer 128).

---

## 1. File layout and compression

- **Spec**: each message is a 2-byte length followed by that many bytes, the first being the type. Compression is not mentioned.
- **Writer**: the length is `<H` and counts the type byte plus the body (1563-1564). The finished file is compressed as one zlib stream (1489-1506).
- **prdemos**: `read()` decompresses with `zlib.decompress()`, then parses the protocol messages.

## 2. Which writer paths reach a demo file

Not stated in the spec, but it decides how many records a message can hold. The writer sends each message type through one of two paths:

- **File and live clients**: `writeToAll` (1529-1535), used by events and per-update diffs.
- **Live clients only**: the `sendAll` methods, called from `writeFullStateToClient` (160-164) when a live client authenticates (153-157). A `sendAll` reaches the file only when a `roundStart` calls it with `client=None`. That happens for `ServerDetails` (264), `Player` (385), `Flags` (926) and `Caches` (1208), and no other class.

So the bulk `sendAll` messages of `Vehicle` (886-899), `Fobs` (999-1006), `Rallies` (1048-1056), `SquadNames` (1175-1185) and `SLOrders` (1281-1288) never appear in demo files. Two of them would fail even on a live client:

```python
# fmt: off
for team in [1, 2]:
    for squad in cls.rallies[team]:
        out += Rallies.serializeRally(team, squad, cls.rallies[team][squad])
# fmt: on
```

`cls.rallies` has only two entries (1015, 1025), so `cls.rallies[2]` raises `IndexError` before anything is written (1050-1052). `SquadNames.sendAll` calls `writeToOneClientOrFile` without the `message` argument (1184):

```python
# fmt: off
Output.writeToOneClientOrFile(client, Output.MESSAGETYPE_SQUADNAME + msg)
# fmt: on
```

## 3. Records per message

| Message | Spec | Writer, demo file | Writer, live `sendAll` only | prdemos |
|---|---|---|---|---|
| PLAYER_ADD (0x11) | one or more | one or more (571-581, 627-629) | - | loop |
| PLAYER_UPDATE (0x10) | one or more | one or more (595-599) | - | loop |
| VEHICLE_ADD (0x21) | one or more | one (834-839) | many, also empty (891-897) | one |
| VEHICLE_UPDATE (0x20) | zero or more | one or more, only written if non-empty (879-880) | many, also empty (898) | loop |
| FOB_ADD (0x30) | one or more | one (983-988) | many (999-1005) | one |
| FOB_REMOVE (0x31) | one or more | one (991-996) | - | one |
| RALLY_ADD (0x60) | one | one (1029-1033) | never written, see section 2 | one |
| SQUAD_NAME (0xA2) | one | one (1169-1172) | never written, see section 2 | one |
| DODLIST (0x01) | 0 or more | one or more, only written if non-empty (329-336) | - | loop |
| SLORDERS (0xA3) | 0 or more | one or more, only written if non-empty (1291-1302) | many | loop |
| PROJECTILE_ADD (0x91) | not in spec | one (1378) | - | one |
| PROJECTILE_REMOVE (0x92) | not in spec | one, one message per removed projectile (1354) | - | one |

- **Spec is wrong** for FOB_REMOVE: the writer never puts more than one FOB in it.
- **Spec is ambiguous** for VEHICLE_ADD and FOB_ADD: "one or more" only happens on live clients. In demo files they always hold one record.
- **Test**: in the 2021 demo, every VEHICLE_ADD (48), FOB_ADD (9), FOB_REMOVE (2), RALLY_ADD (5), SQUAD_NAME (32), PROJECTILE_ADD (488) and PROJECTILE_REMOVE (483) message holds exactly one record.
- **prdemos**: for types marked "loop", reads records until the body ends and returns them as a list of `<Message>Record` objects. For types marked "one", follows the writer: the record's fields sit directly on the message. As a best-effort fallback, a body with more than one record yields one message per record.

## 4. One-byte fields: signedness

The spec writes most one-byte fields as "Byte" with no sign. It says "Unsigned Byte" only for the PLAYER_UPDATE player ID and the DODLIST point count, and "byte (signed)" only for intel. The writer packs every one-byte field as unsigned `<B`, except these signed `<b` fields:

| Message | Field | Spec | Writer | prdemos |
|---|---|---|---|---|
| PLAYER_UPDATE | Health | Byte | `<b` (486), see section 6 | int8 |
| SLORDERS | Order type | "Order type enum", "from 3 to 9" | `<b`, -1 = no order (1274-1278) | int8 |
| INTEL_CHANGE | New intel count | byte (signed) | `<b` (1224, 1247) | int8 |

```python
# fmt: off
if orderWithType is None:
    orderWithType = (
     -1, (0, 0, 0))
return struct.pack('<Bb', (team - 1) * 128 + squad, orderWithType[0]) + positionToByteString(orderWithType[1])
# fmt: on
```

- **Test**: the 2021 demo has 4 SL orders with type -1. The other types seen are 4, 5, 6, 7 and 9.
- **prdemos**: reads every other one-byte field as uint8. This includes PLAYER_UPDATE team (457) and seat number (469), VEHICLE_UPDATE team (755) and FOB_ADD team (1011).

## 5. SERVERDETAILS (0x00)

### Time Per Tick

- **Spec**: "Time Per Tick", float.
- **Writer**: writes `g_update_interval` (272). That is the interval of the timer that writes TICK messages (84, 122-135), set from the `UPDATE_INTERVAL` config (28-29), with a default of 0.3 (10). It is not the unit of a TICK value. TICK counts 0.04 s steps (128), as the spec's TICK sheet says.
- **Test**: both demos store 0.3, and the TICK values are mostly 7 to 9.
- **prdemos**: `demo_time_per_tick` is this raw float. Elapsed time is the sum of `Ticks.ticks` times 0.04 s.

### Integer widths

| Field | Spec | Writer | prdemos |
|---|---|---|---|
| Round length | int16 | `<H` (276) | uint16 |
| Briefing time | int16 | `<H` (277) | uint16 |
| Start time | int32 | `<I` (282) | uint32 |

The two ticket fields are `<H` in the writer (283-284), matching the spec's uint16. The TICKETS_TEAM1/TEAM2 messages, by contrast, are signed `<h` and can be negative (295, 298), matching the spec's int16 for those messages.

### Team order and the opfor/blufor labels

- **Spec**: "Opfor Team Name", "Blufor Team Name", "Opfor tickets", "Blufor tickets", in that order.
- **Writer**: writes team 1 first and team 2 second. Its own constants call team 1 `BLUFOR` and team 2 `OPFOR` (16-17, 256-257). This is the reverse of the spec's labels.

```python
# fmt: off
message += cls.teamnameBlu + '\x00' + cls.teamnameOp + '\x00'
message += struct.pack('<I', cls.roundStartTime)
message += struct.pack('<H', bf2.gameLogic.getTickets(BLUFOR))
message += struct.pack('<H', bf2.gameLogic.getTickets(OPFOR))
message += struct.pack('<f', bf2.gameLogic.getWorldSize()[0] / 1024.0)
# fmt: on
```

- **Which team is opfor**: the writer does not show this. A developer comment on the spec (Jul 2017) says opfor is team 1 in the engine. That matches the spec's order, so the writer's constant names are the misleading part.
- **Starting tickets may be 0**: the writer's own TODO (70-74) says tickets are not yet set when the round starts, which "results in sending 0 for tickets on the first tick". Neither tested demo shows it (650/650 and 750/750).
- **prdemos**: the first string is `opfor_team` and the second `blufor_team`. `tickets1` is team 1 and `tickets2` is team 2.

### Mapsize and trailing data

- **Spec**: Mapsize, float, last row.
- **Writer**: always writes it, as `getWorldSize()[0] / 1024.0` (285), and writes nothing after it (286).
- **JSON extension**: CAS-ual-TY's comments on the spec (2024-2025) describe a JSON string appended after Mapsize. It is absent from this writer build, which predates those comments.
- **Test**: neither tested demo has any bytes after Mapsize, including the January 2026 one. Both store 4.0.
- **prdemos**: reads Mapsize only if 4 bytes remain (`None` otherwise) and ignores any trailing bytes. Whether demos older than this writer build lack Mapsize is unknown.

## 6. PLAYER_UPDATE (0x10)

- **Health**: the spec gives no range or special values. The writer sends signed values (486), and full-state records pack `self.health % 256` as `<B`, which is the same bits (427). 0 to 100 is normal. Out-of-range values become -2, a missing damage value becomes `HEALTH_ERROR` = -128 (344), and a player with no soldier gets 0 (473-482). Test: the 2021 demo contains -2 seventy-one times.

```python
# fmt: off
soldier = p.getDefaultVehicle()
if soldier is not None:
    health = soldier.getDamage()
    if health is not None:
        if not 0 <= health <= 100:
            health = -2
    else:
        health = HEALTH_ERROR
else:
    health = 0
# fmt: on
```

- **isAlive**: the spec only says "isAlive". The writer sends `False` while the player is wounded (man down), not just when dead (511):

```python
# fmt: off
alive = p.isAlive() and not p.isManDown()
# fmt: on
```

- **Flag bits 128 and 1024**: the spec says they are unused. In full-state records the writer sets the flags to `PLAYERUPDATEFLAGS_ALL = 65535`, so both bits are on but carry no data (366, 419, 438). These records are written at round start (385, 603-610). A parser must not read anything for these bits.
- **Negative vehicle IDs**: the spec only says to skip the seat fields. The writer uses -1 when a player leaves a vehicle (844). A player who has not entered one since the tracker started tracking them has -1001 (`VEHICLEID_ERROR_NOTINITIALIZED`, 393, 700).
- **Seat number**: the spec says "Only [0-2]". The writer packs `realityvehicles.getPositionInVehicle(v)` as `<B` without clamping it (862, 469). Test: the 2021 demo only shows 0, 1 and 2.
- **Position**: the writer only sends a position when X or Z changed. A change in Y alone is not sent (522).

## 7. VEHICLE_UPDATE (0x20) health and VEHICLE_DESTROYED (0x22)

- **Vehicle health**: the spec gives no special values. The writer sends -1 for a wreck (negative damage, `HEALTH_WRECK`), -128 when damage is unavailable (`HEALTH_ERROR`) and 0 when damage exceeds 32767 (767-774, 343-344).
- **Deployables**: the spec says nothing special about them. Deployable assets (`tow`, `hmg`, `antiair`, `mortar`) skip the normal destroy path (812-813). Their removal is always written as VEHICLE_DESTROYED with "killer known" = 0 and killer ID 0 (799-804).

## 8. KILL (0x50) and CHAT (0x51)

- **Kill**: the writer writes no message when either the victim or the attacker is missing (664-665). When the weapon object is missing, the weapon string is `?` (666-669). The spec does not mention the `?`.
- **Chat channels 51-53**: the spec lists SERVERMESSAGE (51), SERVERTEAM1MESSAGE (52) and SERVERTEAM2MESSAGE (53). The writer defines them (1068-1070) but never writes them. The channels it writes are 0, `team << 4` for team chat, `team << 4` plus the squad ID for squad chat, and 48/49/50 for engine channel types 4/5/6 (1093-1108).
- **Chat missing from public demos**: the spec says chat is "Sent when someone sends a chat message", but the public demo can leave it out. Server config decides whether all, team and squad chat go into the public file (1119-1128). The private file (`.p.PRdemo`, 1465, 1484) always gets them.

## 9. DODLIST (0x01)

```python
# fmt: off
out += struct.pack('<BBBB', DOD.team, not DOD.inverted, DOD.vehicles, len(DOD.points))
# fmt: on
```

- **Team**: the spec allows (0, 1, 2) without saying what 0 means. In the decompiled server-side `realityzones.py` (game path `mods/pr/python/game/realityzones.py`), team 0 applies to both teams (lines 47 and 88 of that file).
- **Inverted**: the spec says "Inverted (0,1)". The writer sends the negation, `not DOD.inverted` (331). In `realityzones.py` a non-inverted area is a combat area (allowed zone) and an inverted one is a DOD (lines 12-14 and 57-60 of that file). So the wire byte is 1 for a combat area and 0 for a DOD. The list covers every combat area, not only DODs: `getAllDODs()` returns `all_dods` (`realityzones.py` 233-234).
- **DOD Type**: the spec says "Not (yet) used in PR". The writer sends `DOD.vehicles` (331). `realityzones.py` does use it to pick which vehicle and kit types a zone applies to (lines 43-44 and 316-325 of that file). The values are `LAND` 0, `SEA` 1, `PLANES` 2, `CHOPPERS` 3, `ALL` 4, `AERIAL` 5, `DEPLOYABLES` 6, `ANTIAIR` 7, `ANTITANK` 8 and `MINES` 9 (lines 480-490), with a default of 4 (line 266).
- **Test**: in both demos the team 0 area has wire byte 1, the team 1 and team 2 areas have wire byte 0, and every type is 4.
- **prdemos**: `DodListRecord.inverted` holds the raw wire byte, so 1 means *not* inverted.

## 10. Message types missing from the spec

| Type | Writer name | Format | Records |
|---|---|---|---|
| 0x90 | `MESSAGETYPE_PROJECTILE_UPDATE` | uint16 id, int16 yaw, position (1361) | one or more (1349-1364) |
| 0x91 | `MESSAGETYPE_PROJECTILE_ADD` | uint16 id, uint8 player id, uint8 type, string template, int16 yaw, position (1378) | one |
| 0x92 | `MESSAGETYPE_PROJECTILE_REMOVE` | uint16 id (1354) | one |
| 0x80 | `MESSAGETYPE_MARKER_ADD` | uint16 index, uint8 team, position, string (1323) | never written |
| 0x81 | `MESSAGETYPE_MARKER_REMOVE` | uint16 index, native byte order (1334) | never written |
| 0xFD | `MESSAGETYPE_ADMINERROR` | - (1426) | never written |
| 0xFE | `MESSAGETYPE_ADMINMESSAGE` | - (1427) | never written |

```python
# fmt: off
Output.writeToAll(Output.MESSAGETYPE_PROJECTILE_ADD, struct.pack('<HBB', cls.index, proj.player.index, type) + proj.templateName + '\x00' + struct.pack('<h', yaw) + positionToByteString(pos))
# fmt: on
```

- **Projectile IDs**: wrap at 65535 and skip IDs still in use (1369-1370).
- **Projectile type**: comes from `realityconstants.getProjectileType` (1373). It is not documented here.
- **Projectile removal**: a projectile is removed when it becomes invalid or its Y position is exactly 0.0 (1352-1354).
- **Never written**: `Markers.markAdd` and `Markers.markDel` are never registered as handlers (1309-1311). No other decompiled server module references them, the marker types or 0xFD/0xFE.
- **prdemos**: parses 0x90-0x92. The other four types come out as `UnknownMessage`.

## JS viewer note

For users of the JS viewer (`realitytracker/js/parser.js`): it reads the TICK value with `getInt8` (parser.js line 97). The writer sends an unsigned byte capped at 255 (129-132), so any TICK over 127 counts backwards in the viewer's clock.
