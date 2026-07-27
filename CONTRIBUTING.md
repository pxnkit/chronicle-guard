# Contributing

## Before opening a pull request

1. Create a focused branch
2. Add or update tests
3. Run `ruff check .`
4. Run `mypy src`
5. Run `pytest`
6. Run `npm test`
7. Update the relevant card or protocol document

## Research changes

Changes to treatments, gold answers, splitting, estimands, or headline metrics require:

- A schema or config version change
- A regenerated dataset digest
- A note in the claims ledger
- A leakage check
- A reasoned compatibility decision

## Code style

Prefer small typed interfaces and deterministic defaults. Keep model-provider logic behind adapters. Preserve raw evidence and provenance.

## Pull request scope

One pull request should solve one problem. Include the failure mode, design choice, verification, and remaining limit.

