# /// script
# requires-python = ">=3.14"
# dependencies = ["prdemos"]
#
# [tool.uv.sources]
# prdemos = { path = "../prdemos", editable = true }
# ///
"""Benchmark prdemos.read() on a real demo file."""

import time
import sys
from pathlib import Path
import prdemos

DEMO = Path("../pr-data/analyses/2026-01-24-saaremaa-winter/data/tracker_2026_01_24_18_32_56_saaremaa_winter_gpm_cq_64.PRdemo")
RUNS = 5

times = []
msg_count = 0

for i in range(RUNS):
    start = time.perf_counter()
    count = 0
    for msg in prdemos.read(DEMO):
        count += 1
    elapsed = time.perf_counter() - start
    times.append(elapsed)
    msg_count = count
    print(f"Run {i+1}: {elapsed:.3f}s ({count} messages)")

avg = sum(times) / len(times)
best = min(times)
per_msg = best / msg_count * 1_000_000

print(f"\n{msg_count} messages, {RUNS} runs")
print(f"Best: {best:.3f}s, Avg: {avg:.3f}s")
print(f"Per message: {per_msg:.1f} µs")
