# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.2] - 2026-12-03

### Fixed
- Lint job in CI: `zip()` calls in the table printer are now strict (ruff B905).

## [1.0.1] - 2026-12-03

### Added
- `pyproject.toml`: the project is now installable and provides the `invctl` command.
- Edge case tests for validation, CSV export, history limit and the `INVCTL_DB` variable.
- `ruff` and `mypy` as optional development dependencies, with a lint and type-check job in CI.

### Changed
- CI installs the package instead of relying on `PYTHONPATH`.
- README: dynamic release badge and updated installation instructions.

### Fixed
- A negative `--min` is now rejected with a clear message instead of a misleading error.
- Empty SKU or name is now rejected.
- Adding a duplicate SKU now reports that the item already exists.

## [1.0.0] - 2026-12-03

### Added
- First release: add items, register stock in and out, low-stock alerts,
  movement history and CSV export. Pure Python, standard library only.

[1.0.2]: https://github.com/felipedev-ti/inventory-control/compare/v1.0.1...v1.0.2
[1.0.1]: https://github.com/felipedev-ti/inventory-control/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/felipedev-ti/inventory-control/releases/tag/v1.0.0
