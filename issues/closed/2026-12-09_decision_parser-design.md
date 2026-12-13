# Parser Design

## Context

Two existing PR demo parsers were evaluated:

1. **my-prdemoanalyzer** - procedural, manual position tracking via `(value, pos)` tuples, `read_instructions` list pattern
2. **demo_analyzer (cassius23)** - DRF-style declarative fields with metaclass, DataView buffer abstraction, FlagsField with validators

## Decision

When prdemos replaces demo_analyzer's internals, the parser will combine strengths of both:

**From my-prdemoanalyzer:**
- Simple string reading (`bytes.find(b"\x00")` instead of byte-by-byte loop)
- Straightforward control flow, no metaclass magic

**From demo_analyzer:**
- Buffer abstraction (auto-advancing position, bounds checking)
- Flag-based conditional field parsing (essential for PLAYER_UPDATE, VEHICLE_UPDATE)
- Composition for nested structures (e.g. Position inside PlayerUpdate)

**New in prdemos:**
- No DRF-style metaclass/serializer pattern (over-engineered for read-only parsing)
- No encode support (we only read demos, never write them)
- Performance-conscious (batch processing many files)

## Status

Implemented in [the native parser design](2026-12-09_design_native-parser.md). prdemos has its own parser and no longer depends on demo_analyzer.
