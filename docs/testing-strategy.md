# Testing Strategy

This repository applies unit testing principles inspired by *Unit Testing: Principles, Practices, and Patterns*.

## How the code is organized for testability

- core decision logic lives in `src/enterprise_macos_ops/`
- CLI scripts mainly parse arguments, gather inputs, and call the core logic
- side effects such as filesystem writes, DMG mounting, and `scutil` execution are pushed to the edge

## Test layers

- Unit tests verify pure transformations and planning decisions in isolation.
- Integration tests verify end-to-end script behavior using fixtures, temporary directories, and safe dry-run paths.
- The test suite avoids mocking internal logic that can be tested directly.

## Quality gates

- `make compile`
- `make test-unit`
- `make test-integration`
- `make test`

Unit tests should fail fast and clearly identify the broken rule. Integration tests should prove that the script can be invoked the way an operator or CI job will actually invoke it.

