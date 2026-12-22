# Architecture

Why the code is laid out as it is. What each module holds is in its docstrings.

## Layers

Bytes become messages in three layers, each knowing only the one below: the reader decompresses a file, the parser splits and decodes bytes, the message dataclasses hold no format knowledge at all. `GameState` and `tickets` sit on top of the message stream and never touch bytes. The parser keeps no state between messages, so state lives in exactly one place: `GameState`, which applies the stream one frame at a time. The vehicle and faction tables stand apart, ported from the game's Python and used by whoever needs them. Message classes take the spec's names and hold values as the writer writes them, raw units included; conversions live in `GameState`.

## Public API

The `prdemos` namespace is the only public API: `__init__.py` re-exports the public names and lists them in `__all__`. Every module but `tickets` has a leading underscore, so files can be split, renamed or merged without breaking a consumer. `tickets` is a public submodule because the ledger brings its own family of types (entries, causes, the ledger), which would crowd the top namespace.

## Ledger shape

An entry has a cause rather than being a subclass of one: the same `Down` or `VehicleLoss` object is what `Ledger.uncharged` lists when no ticket charged it, so a loss means one thing whether or not it cost a ticket.

## Principles

1. **The tracker's code is the spec.** In practice `realitytracker.py` is the only demo writer, and the published protocol spec is incomplete and vague, so the library relies on that code's details: what it writes, when, and in which order. Comments cite it by line.
2. **Standard library only.** No runtime dependencies, so installing prdemos never conflicts with anything.
3. **Keep work out of the core until it is a fact of the game.** A rule moves from `tickets` into `GameState` only when it means the same to every consumer and is easy to get wrong when redone; a count of consumers alone is not the test.
