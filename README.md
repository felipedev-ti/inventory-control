# Inventory Control

[Português (resumo)](README.pt-BR.md)

[![Tests](https://github.com/felipedev-ti/inventory-control/actions/workflows/tests.yml/badge.svg)](https://github.com/felipedev-ti/inventory-control/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
[![release](https://img.shields.io/github/v/release/felipedev-ti/inventory-control)](https://github.com/felipedev-ti/inventory-control/releases)

Command-line inventory control written in **pure Python**, using only the standard library. No runtime dependencies.

It tracks items, records every stock entry and exit in a history, warns when an item falls to its minimum level, and exports reports as CSV. It was inspired by real stock routines: pharmacy, laboratory and supplies control in a hospital.

## Requirements

- Python 3.10 or newer

## Usage

```bash
git clone https://github.com/felipedev-ti/inventory-control.git
cd inventory-control
python3 -m venv .venv
source .venv/bin/activate
pip install .

invctl add GLV-01 "Nitrile gloves" --min 5
invctl in GLV-01 20 --note "supplier delivery"
invctl out GLV-01 16 --note "ward 2"
invctl list
invctl low
invctl history GLV-01
invctl export -o stock.csv
```

| Command | What it does |
|---|---|
| `add SKU NAME [--min N]` | Register a new item with an optional minimum level |
| `in SKU QTY [--note TEXT]` | Register stock entering |
| `out SKU QTY [--note TEXT]` | Register stock leaving (never goes below zero) |
| `list` | Show all items and their status |
| `low` | Show only items at or below their minimum |
| `history [SKU] [--limit N]` | Show recent movements |
| `export [-o FILE]` | Export items as CSV (stdout by default) |

The database lives at `~/.local/share/invctl/inventory.db`. Override it with `--db PATH` or the `INVCTL_DB` environment variable.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
```

The dev tools (`ruff`, `mypy`) are only used while developing; the program itself has no dependencies.

## Standard library modules used

`sqlite3`, `dataclasses`, `argparse`, `csv`, `pathlib`, `datetime`, `unittest`

## License

[MIT](LICENSE)
