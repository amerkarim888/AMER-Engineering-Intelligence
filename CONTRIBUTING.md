# Contributing

This is a personal engineering project, but the structure is meant to be readable and extendable.

## Adding a formula

1. Add a `Formula` entry to `api/app/formulas.py` with variables, a solver for **every** variable, the assumptions, tags and the reference it comes from.
2. If the formula needs a new unit, add it to `api/app/units.py` with its dimension and exact conversion factor.
3. Add a test in `api/tests/test_formulas.py` with a value you can check by hand.
4. Run `cd api && python3 -m pytest`.

A formula without a source and a hand-checked test will not be merged.

## Code style

- Python: type hints on public functions, docstrings that explain the engineering rather than restating the code.
- TypeScript: `strict` mode, no `any` in new code.
- UI: keep the obsidian/emerald/pearl identity, keep focus states and reduced-motion support.

## Honesty rule

If something is simulated, label it simulated. If it needs a paid service, say so and leave it out of the running build. Claims in the README must be reproducible from the repository.
