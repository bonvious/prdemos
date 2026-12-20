# Game version and bleed rules

The ticket ledger decides when a team bleeds (`issues/closed/2026-12-13_ticket-ledger/design.md`, Known gaps) from bleed rules that may have changed between game versions, and from a bleed-flag table taken from the current map configs. Older demos may have run on map versions whose flags or `areaValue`s differ.

## Questions

- Which PR version introduced the capped-flag exclusion from area value? Find it in the PR changelogs.
- Did other bleed rules change across versions (round-start delay, multiplier ramp, old bleed system)?
- Does `ServerDetails.version` hold the game version or only the demo format version?
- If only the format, how can a demo's game version be told otherwise, for example by its date?

## Output

Findings: a version-to-rules table and how to read a demo's version. Feeds when a team bleeds in ledger slices 2 and 5.
