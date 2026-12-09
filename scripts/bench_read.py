"""Benchmark prdemos.read() on a real demo file."""

import argparse
import time
from pathlib import Path

import prdemos

RUNS = 5

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("demo", type=Path, help="path to a .PRdemo file")
args = parser.parse_args()

times = []
msg_count = 0

for i in range(RUNS):
    start = time.perf_counter()
    count = 0
    for msg in prdemos.read(args.demo):
        count += 1
    elapsed = time.perf_counter() - start
    times.append(elapsed)
    msg_count = count
    print(f"Run {i + 1}: {elapsed:.3f}s ({count} messages)")

avg = sum(times) / len(times)
best = min(times)
per_msg = best / msg_count * 1_000_000

print(f"\n{msg_count} messages, {RUNS} runs")
print(f"Best: {best:.3f}s, Avg: {avg:.3f}s")
print(f"Per message: {per_msg:.1f} µs")
