"""SQLite storage layer for items and stock movements."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    sku          TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    quantity     INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    min_quantity INTEGER NOT NULL DEFAULT 0 CHECK (min_quantity >= 0)
);
CREATE TABLE IF NOT EXISTS movements (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    sku        TEXT NOT NULL REFERENCES items(sku),
    delta      INTEGER NOT NULL,
    note       TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


class InventoryError(Exception):
    """Raised for any expected, user-facing inventory problem."""


@dataclass(frozen=True)
class Item:
    sku: str
    name: str
    quantity: int
    min_quantity: int

    @property
    def is_low(self) -> bool:
        return self.quantity <= self.min_quantity


@dataclass(frozen=True)
class Movement:
    sku: str
    delta: int
    note: str
    created_at: str


class Inventory:
    def __init__(self, path: str | Path) -> None:
        path = str(path)
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)

    def __enter__(self) -> "Inventory":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def add_item(self, sku: str, name: str, min_quantity: int = 0) -> Item:
        sku, name = sku.strip(), name.strip()
        if not sku or not name:
            raise InventoryError("SKU and name must not be empty")
        if min_quantity < 0:
            raise InventoryError("minimum quantity must not be negative")
        try:
            with self._conn:
                self._conn.execute(
                    "INSERT INTO items (sku, name, min_quantity) VALUES (?, ?, ?)",
                    (sku, name, min_quantity),
                )
        except sqlite3.IntegrityError as exc:
            raise InventoryError(f"item '{sku}' already exists") from exc
        return self.get(sku)

    def get(self, sku: str) -> Item:
        row = self._conn.execute("SELECT * FROM items WHERE sku = ?", (sku,)).fetchone()
        if row is None:
            raise InventoryError(f"unknown item '{sku}'")
        return Item(**dict(row))

    def move(self, sku: str, delta: int, note: str = "") -> Item:
        """Apply a stock movement (positive = in, negative = out)."""
        item = self.get(sku)
        if item.quantity + delta < 0:
            raise InventoryError(
                f"not enough stock for '{sku}': have {item.quantity}, need {-delta}"
            )
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._conn:
            self._conn.execute(
                "UPDATE items SET quantity = quantity + ? WHERE sku = ?", (delta, sku)
            )
            self._conn.execute(
                "INSERT INTO movements (sku, delta, note, created_at) VALUES (?, ?, ?, ?)",
                (sku, delta, note, now),
            )
        return self.get(sku)

    def list_items(self) -> list[Item]:
        rows = self._conn.execute("SELECT * FROM items ORDER BY name").fetchall()
        return [Item(**dict(row)) for row in rows]

    def low_stock(self) -> list[Item]:
        return [item for item in self.list_items() if item.is_low]

    def movements(self, sku: str | None = None, limit: int = 20) -> list[Movement]:
        query = "SELECT sku, delta, note, created_at FROM movements"
        params: list = []
        if sku is not None:
            self.get(sku)  # raises if unknown
            query += " WHERE sku = ?"
            params.append(sku)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        return [Movement(**dict(row)) for row in self._conn.execute(query, params)]
