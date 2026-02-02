"""Trace revives and their related is_alive changes."""

from pathlib import Path
import prdemos

DEMO = Path("../pr-data/analyses/2026-01-24-saaremaa-winter/data/tracker_2026_01_24_18_32_56_saaremaa_winter_gpm_cq_64.PRdemo")

game = prdemos.GameState(prdemos.read(DEMO))

# Track pending downs: player_id -> tick they were downed
pending_downs = {}
found = 0

for tick in game:
    revives_this_tick = set()
    alive_this_tick = set()
    kills_this_tick = {}

    for msg in tick.messages:
        if msg.type == "KILL":
            kills_this_tick[msg.data["victim"]] = msg.data
        elif msg.type == "REVIVE":
            revives_this_tick.add(msg.data["patient"])
        elif msg.type == "PLAYER_UPDATE":
            for p in msg.data:
                if "is_alive" in p and p["is_alive"]:
                    alive_this_tick.add(p["id"])

    # Log kills
    for vid in kills_this_tick:
        pending_downs[vid] = tick.number

    # Check revives
    for pid in revives_this_tick:
        down_tick = pending_downs.pop(pid, None)
        name = game.players.get(pid, {}).get("name", "?")
        also_alive = pid in alive_this_tick

        # Find message order within tick
        revive_idx = None
        alive_idx = None
        for i, msg in enumerate(tick.messages):
            if msg.type == "REVIVE" and msg.data["patient"] == pid:
                revive_idx = i
            if msg.type == "PLAYER_UPDATE":
                for p in msg.data:
                    if p.get("id") == pid and "is_alive" in p and p["is_alive"]:
                        alive_idx = i

        print(f"Tick {tick.number}: REVIVE {name} (id={pid}), downed at tick {down_tick}, is_alive in same tick: {also_alive}, revive_msg_idx: {revive_idx}, alive_msg_idx: {alive_idx}")
        found += 1

    if found >= 20:
        break
