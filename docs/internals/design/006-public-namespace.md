# ADR-006: One Public Namespace

## Context

Every message type could be imported from two places, `prdemos` and `prdemos.messages`, and the README endorsed both. Parser internals such as `Buffer`, the `parse_*` functions and `MSG_PARSERS` had no underscore, so nothing marked them as private. Each public path is a promise to consumers, and two paths for the same class meant the module layout could never change without breaking someone.

Options considered:

- **A. Flat facade**: modules private, the `prdemos` namespace is the only public path
- **B. Functions on top, types in a submodule**: `prdemos.read` plus `prdemos.messages.Kill`
- **C. Both paths**, with one marked as preferred in the docs
- **D. Flat, listed once**: star re-export from `messages.__all__` to avoid listing every name twice

## Decision

Option A. All modules get a leading underscore (`_messages.py`, `_parser.py`, `_reader.py`, `_vehicles.py`). `__init__.py` re-exports the public names and lists them in `__all__`. The `messages` module is no longer exported.

Consumers import once and qualify names, with no alias. `pr` would read as Project Reality, the game, and a full `prdemos.Kill` is short enough for `case` patterns:

```python
import prdemos

for msg in prdemos.read("tracker.PRdemo"):
    match msg:
        case prdemos.Kill(attacker=a, victim=v):
            ...
```

Reasons:

- The standard library's `ast` has the same shape: `ast.parse()` next to its node classes in one flat namespace, matched with `case ast.Call(...)`
- PEP 8 marks internal modules with a leading underscore and the public API with `__all__`
- A single path means docs, autocomplete and tracebacks agree
- Dotted names in `case` can't turn into capture patterns, unlike a bare `case Kill:`
- Private modules can be split or renamed freely

Option B would give a namespace that holds only types, at the cost of two imports in every script. Option C keeps the double promise. Option D needs a star import and a suppressed lint rule to save a list that ruff keeps sorted anyway.

## Status

Implemented. Tests import internals from `prdemos._parser` and public names from `prdemos`.
