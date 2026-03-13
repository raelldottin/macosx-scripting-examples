# Contributing

## Branching

Treat the default branch as protected and merge into it only through reviewed pull requests.

- feature work: `feature/<ticket>-<summary>`
- urgent fixes: `hotfix/<ticket>-<summary>`
- release prep: `release/<version>`
- automation-assisted working branches: `codex/<summary>`

Before opening a pull request:

1. rebase or merge the latest default branch into your topic branch
2. run `make compile` and `make test`
3. document operator-facing changes in `README.md` or `docs/`
4. confirm secrets, tenant identifiers, and internal URLs are not present in code, fixtures, or screenshots

## Review expectations

Changes should be small, auditable, and easy to roll back.

- keep CLI scripts thin and put decision logic in `src/`
- prefer explicit flags over hidden environment behavior
- add unit tests for business logic and integration tests for workflow boundaries
- default destructive actions to plan mode or `--dry-run`

## Commit guidance

- use imperative commit messages
- keep one operational concern per commit when practical
- link the internal ticket or change request in the pull request body, not in code comments

