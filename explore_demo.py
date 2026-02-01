#!/usr/bin/env python3
"""Explore PRdemo file structure and message types."""

from collections import Counter
from demo_analyzer.helpers import open_demo
from demo_analyzer.messages import type_to_serializer
from demo_analyzer.constants import MessageTypes

# %%
DEMO_PATH = "../pr-data/analyses/2026-01-24-saaremaa-winter/data/tracker_2026_01_24_18_32_56_saaremaa_winter_gpm_cq_64.PRdemo"

# %%
# Count message types and extract game info
message_counts = Counter()
parse_errors = Counter()
total_messages = 0
game_info = {}
players_seen = set()
kills = []

with open_demo(DEMO_PATH) as demo:
    for i, msgview in enumerate(demo):
        total_messages += 1
        message_counts[msgview.type] += 1

        # Try to parse
        try:
            serializer = type_to_serializer(msgview.type)
            msg = serializer(buffer=msgview)

            # Extract useful info
            if msgview.type == MessageTypes.SERVER_DETAILS:
                game_info = msg.data
            elif msgview.type == MessageTypes.PLAYER_ADD:
                for player in msg.data:
                    players_seen.add(player['ign'])
            elif msgview.type == MessageTypes.KILL:
                kills.append(msg.data)

        except KeyError:
            parse_errors[msgview.type] += 1
        except Exception as e:
            print(f"Parse error at message {i}, type {msgview.type}: {e}")

print(f"\n{'='*60}")
print(f"Processed {total_messages} total messages")
print(f"{'='*60}")

# %%
print("Message Type Counts:")
for msg_type, count in message_counts.most_common():
    has_serializer = "✓" if msg_type not in parse_errors else "✗"
    print(f"  {has_serializer} {msg_type.name:20s} {msg_type.value.hex():4s} : {count:5d}")

# %%
if parse_errors:
    print("\nMissing serializers:")
    for msg_type, count in parse_errors.most_common():
        print(f"  {msg_type.name:20s} {msg_type.value.hex():4s} : {count:5d}")
else:
    print("\n✓ All message types have serializers!")

# %%
# Sample parsed messages
print("\nSample parsed messages:")
with open_demo(DEMO_PATH) as demo:
    samples = {
        MessageTypes.CHAT: None,
        MessageTypes.SQUADNAME: None,
        MessageTypes.INTEL_CHANGE: None,
        MessageTypes.SLORDERS: None,
        MessageTypes.DOD_LIST: None,
    }

    for msgview in demo:
        if msgview.type in samples and samples[msgview.type] is None:
            try:
                serializer = type_to_serializer(msgview.type)
                msg = serializer(buffer=msgview)
                samples[msgview.type] = msg.data
            except Exception as e:
                print(f"Error parsing {msgview.type.name}: {e}")

        if all(v is not None for v in samples.values()):
            break

    for msg_type, data in samples.items():
        if data:
            print(f"\n{msg_type.name}:")
            print(f"  {data}")

# %%
# Game summary
if game_info:
    print("\n" + "="*60)
    print("GAME SUMMARY")
    print("="*60)
    print(f"Server: {game_info.get('server_name', 'Unknown')}")
    print(f"Map: {game_info['map']['name']} - {game_info['map']['gamemode']}")
    print(f"Teams: {game_info.get('blufor_team', '?')} vs {game_info.get('opfor_team', '?')}")
    print(f"Round length: {game_info.get('round_length', 0)} seconds ({game_info.get('round_length', 0) // 60} minutes)")
    print(f"Starting tickets: {game_info.get('tickets1', 0)} / {game_info.get('tickets2', 0)}")
    print(f"Players seen: {len(players_seen)}")
    print(f"Total kills: {len(kills)}")
    print(f"Time per tick: {game_info.get('demo_time_per_tick', 0)} seconds")
