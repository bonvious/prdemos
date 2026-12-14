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
