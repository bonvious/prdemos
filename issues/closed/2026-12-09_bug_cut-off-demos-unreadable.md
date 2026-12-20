---
severity: medium (demos of crashed rounds can't be read at all)
---

# Demos cut off mid-recording can't be read

## Summary

When a server dies mid-game, its demo file ends abruptly. realitytracker usually reads such files. **[reported: by the maintainer, not reproduced here]**

prdemos raises `zlib.error` on a demo file cut off partway and yields no messages at all. **[tested: the test fixture cut at half its size raises "Error -5 while decompressing data: incomplete or truncated stream"]**

## Cause

`read()` in `src/prdemos/reader.py` decompresses the whole file with one `zlib.decompress()` call, which rejects compressed data without its proper ending. **[known: from the code]**

## Proposed fix

- Decompress with `zlib.decompressobj()`, which returns everything decompressible so far. **[tested: on the fixture cut at half its size it returns 2791 bytes without an error, with `eof = False`]**
- `parse()` already stops cleanly at the last complete message when the data ends mid-message. **[tested: the half-cut fixture yields 3 complete messages; decompressed fixture data cut by 5 bytes yields 49 of 50]**
- Emit a Python warning when the compressed data has no proper ending (`eof` is False), so a crashed round isn't mistaken for a short one. Without it, the only hint is the missing `RoundEnd`.
- Add a test that reads a cut copy of the fixture.
- Update `docs/api/reader.md`.

## Open questions

- Is a real crashed-server demo cut off the same way as an artificially cut file? **[unknown: no crashed-server demo tested yet]** Test the fix against a real one before closing.
- Warning, or read silently?

## Decision (2026-12-14)

- `read()` yields every message before the damage, then raises `DemoError` saying where it stopped. No warning: a library warning floods loops over many demos and code can't act on it.
- `DemoError` is only for damaged bytes: failed decompress, a file ending mid-message. Unknown message types are not errors: the parser already yields `UnknownMessage` and goes on, so new types like projectiles once were are skippable.
- An intact file without `RoundEnd` is not a read error. That is a round outcome (`2026-12-14_feature_round-outcome.md`), and the ticket ledger raises on it.

## Resolution (2026-12-20)

### What damaged demos look like

The writer (`realitytracker.py`, `Output`) records uncompressed to `<name>.PRdemo.incomplete` and zips it to `.PRdemo` only at round end. After a crash, `zipOldFiles()` zips the leftover `.incomplete` file on the next server start. **[known: from the writer code]**

Across the 26,728 demos in the analysis database (49 with parse errors): **[tested: on the dump]**

- Crashed rounds are intact zlib streams without `RoundEnd`. About half end mid-message (29 of a random 60 of the 398 incomplete rounds). The old parser dropped that partial message silently.
- 7 files are zlib streams cut off at a multiple of 4096 bytes: the zipped file itself was cut mid-write or mid-copy. This is the `Error -5` of this issue.
- 30 files (`Error -3 unknown compression method`) hold only zero bytes. Nothing can be read from them.
- 4 files are intact zlib, but their messages lose sync partway. In the 2 measured, 13 and 133 stray bytes, one a copy of an earlier message's tail, then valid messages resume and run to the end of the file. The parser crashed on 2 with a bare `struct.error`. The other 2 parsed, and their garbage messages broke the game state code instead.
- 7 files of 8 bytes are valid empty streams: an empty demo, not damage.

### Fix

- `read()` decompresses with one `zlib.decompressobj()` call, which returns all a cut-off stream holds where `zlib.decompress()` raises. No demo in the database is corrupt inside its stream, so decompressing in chunks to keep output before a zlib error would buy nothing.
- `parse_messages()` raises `DemoError` when data ends mid-message or holds an empty message. `parse()` raises it when a known type's body doesn't parse, or when its parser reads more or less than the whole body. Each names the byte offset.
- The exact-read check is the desync detector: a misplaced boundary almost never leaves a body its parser reads exactly. It fires 700 bytes before the first unknown type byte in both measured desyncs, and 400 KB earlier than the parse crash in one. None of 431 intact demos trips it. **[tested]**
- `read()` yields every whole message before the damage, then raises `DemoError` (exported as `prdemos.DemoError`) with the cause and byte offset, not the path: the caller has it. For a cut-off stream the cause is the cut, not the partial message it leaves.
- The message stream has no checksum, so messages right before the detected damage can hold garbage. In one desync demo the damage starts inside a `PlayerUpdate` that parses exactly, and its garbage still reaches the caller.
- Speed is unchanged: 1.98 s best against 2.01 s before on a 69,598-message demo. **[tested: `scripts/bench_read.py`]**
- Tests: `test_read_crashed_round_yields_whole_messages_then_raises`, `test_read_cut_off_file_yields_whole_messages_then_raises`, and parser tests for a mid-message end, a body that doesn't parse and a body with bytes left over.
- `docs/api/reader.md` and `docs/api/parser.md` document `DemoError`. Resyncing past a desync is in the backlog.
