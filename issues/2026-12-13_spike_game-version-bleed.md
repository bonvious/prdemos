# Game version and bleed rules

The ticket ledger's bleed window (`2026-12-13_ticket-ledger/design.md`, Known gaps) depends on bleed rules that changed between game versions. In current server code a flag being capped stops counting for its owner as soon as the cap starts (`docs/tickets.md`, Area bleed), so a team bleeds while still holding its last flag. Older demos likely predate this.

## Questions

- Which PR version introduced the capped-flag exclusion from area value? Find it in the PR changelogs.
- Did other bleed rules change across versions (round-start delay, multiplier ramp, old bleed system)?
- Does `ServerDetails.version` hold the game version or only the demo format version?
- If only the format, how can a demo's game version be told otherwise, for example by its date?

## Output

Findings: a version-to-rules table and how to read a demo's version. Feeds the bleed window in ledger slices 2 and 5.
