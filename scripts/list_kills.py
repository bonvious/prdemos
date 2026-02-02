"""List first kills with approximate game time."""

from pathlib import Path
import prdemos

DEMO = Path("../pr-data/analyses/2026-01-24-saaremaa-winter/data/tracker_2026_01_24_18_32_56_saaremaa_winter_gpm_cq_64.PRdemo")

game = prdemos.GameState(prdemos.read(DEMO))

kill_count = 0
for tick in game:
    for msg in tick.messages:
        if msg.type == "KILL":
            attacker = game.players.get(msg.data["attacker"], {})
            victim = game.players.get(msg.data["victim"], {})
            time_sec = tick.number * 0.3
            minutes = int(time_sec // 60)
            seconds = int(time_sec % 60)
            print(f"[{minutes:02d}:{seconds:02d}] {attacker.get('name', '?')} killed {victim.get('name', '?')} with {msg.data.get('weapon', '?')}")
            kill_count += 1
            if kill_count >= 15:
                break
    if kill_count >= 15:
        break
