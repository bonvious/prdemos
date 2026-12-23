# Partial results

## Summary

prdemos takes a demo of any game mode. It says what it knows and leaves the rest visibly open: every answer is right, marked as not certain, or missing (None, unclear, `Unexplained`). It does not raise because of the mode; errors are for damaged files.

Most of it already works that way. The ledger ran on 50 rounds of 6 modes without raising, and what it can't trace ends up in `Unexplained`: 46% of the lost tickets on CNC, 2% or less on the others.

## Where it breaks the rule

- `Ledger.uncharged` lists losses that never cost a ticket by the mode's rules, though it is meant as a sign that something went off. On insurgency, insurgent soldiers and vehicles are free (`gamemodes/insurgency.py:459-472`): 4,601 of 8,087 losses in 8 rounds. On gungame no round lost a ticket: 2,499 of 2,499.
- `Bleed` does not say how it was judged. Give it `certain`: True by the area rule on a known layer, False by the last-flag rule, which guesses the mains from their radius and misses bleed on the Falklands.
- `Status.DEAD` does not say that a down player written with health 0 reads as dead. One sentence in its docstring.
- `tickets.py` calls vehicle warfare not supported, yet 98% of its lost tickets are explained. Say what is missing instead: bleed by the area rule.

## To do

- The four above, with a test each for `uncharged` on insurgency and `Bleed.certain`.
- The rule itself as a principle in `dev/architecture.md`.
