# Architecture Notes

## Repository structure

- `scripts/`: operator-facing entrypoints
- `src/enterprise_macos_ops/`: reusable, testable domain logic
- `tests/unit/`: isolated tests for parsing, planning, and validation
- `tests/integration/`: CLI and filesystem workflow tests
- `legacy/`: historical examples retained for reference

## Design choices

- Python standard library only, so the repository is easy to run on managed macOS endpoints.
- Business logic is separated from command execution so unit tests can stay deterministic.
- Scripts emit JSON by default to support ITSM, asset, and evidence-collection workflows.
- Vendor-neutral interfaces are preferred over scripts that embed assumptions about a specific management stack.

