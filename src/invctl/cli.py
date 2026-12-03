"""Command-line interface for invctl."""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

from . import __version__
from .db import Inventory, InventoryError, Item


def default_db_path() -> Path:
    env = os.environ.get("INVCTL_DB")
    if env:
        return Path(env)
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "invctl" / "inventory.db"


def positive_int(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def non_negative_int(value: str) -> int:
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return number


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows, strict=True)]
    line = "  ".join(h.ljust(w) for h, w in zip(headers, widths, strict=True))
    print(line)
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print("  ".join(str(c).ljust(w) for c, w in zip(row, widths, strict=True)))


def item_rows(items: list[Item]) -> list[list[str]]:
    return [
        [i.sku, i.name, str(i.quantity), str(i.min_quantity), "LOW" if i.is_low else "ok"]
        for i in items
    ]


ITEM_HEADERS = ["SKU", "NAME", "QTY", "MIN", "STATUS"]


def cmd_add(inv: Inventory, args: argparse.Namespace) -> int:
    item = inv.add_item(args.sku, args.name, args.min_quantity)
    print(f"added {item.sku} ({item.name}), minimum {item.min_quantity}")
    return 0


def cmd_in(inv: Inventory, args: argparse.Namespace) -> int:
    item = inv.move(args.sku, args.quantity, args.note)
    print(f"{item.sku}: +{args.quantity} -> {item.quantity} in stock")
    return 0


def cmd_out(inv: Inventory, args: argparse.Namespace) -> int:
    item = inv.move(args.sku, -args.quantity, args.note)
    print(f"{item.sku}: -{args.quantity} -> {item.quantity} in stock")
    if item.is_low:
        print(f"warning: {item.sku} is at or below its minimum ({item.min_quantity})")
    return 0


def cmd_list(inv: Inventory, args: argparse.Namespace) -> int:
    items = inv.list_items()
    if not items:
        print("no items registered yet")
        return 0
    print_table(ITEM_HEADERS, item_rows(items))
    return 0


def cmd_low(inv: Inventory, args: argparse.Namespace) -> int:
    items = inv.low_stock()
    if not items:
        print("all items are above their minimum")
        return 0
    print_table(ITEM_HEADERS, item_rows(items))
    return 0


def cmd_history(inv: Inventory, args: argparse.Namespace) -> int:
    moves = inv.movements(args.sku, args.limit)
    if not moves:
        print("no movements recorded")
        return 0
    rows = [[m.created_at, m.sku, f"{m.delta:+d}", m.note] for m in moves]
    print_table(["WHEN (UTC)", "SKU", "DELTA", "NOTE"], rows)
    return 0


def cmd_export(inv: Inventory, args: argparse.Namespace) -> int:
    out = open(args.output, "w", newline="", encoding="utf-8") if args.output else sys.stdout
    try:
        writer = csv.writer(out)
        writer.writerow(["sku", "name", "quantity", "min_quantity", "status"])
        for row in item_rows(inv.list_items()):
            writer.writerow(row)
    finally:
        if args.output:
            out.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="invctl", description="Command-line inventory control (standard library only)."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=default_db_path(),
        help="database file (default: $INVCTL_DB or XDG data dir)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="register a new item")
    p.add_argument("sku")
    p.add_argument("name")
    p.add_argument(
        "--min",
        type=non_negative_int,
        default=0,
        dest="min_quantity",
        help="minimum quantity before the item is flagged as low",
    )
    p.set_defaults(func=cmd_add)

    for name, func, text in (
        ("in", cmd_in, "register stock entering"),
        ("out", cmd_out, "register stock leaving"),
    ):
        p = sub.add_parser(name, help=text)
        p.add_argument("sku")
        p.add_argument("quantity", type=positive_int)
        p.add_argument("--note", default="", help="optional note for the history")
        p.set_defaults(func=func)

    sub.add_parser("list", help="list all items").set_defaults(func=cmd_list)
    sub.add_parser("low", help="list items at or below minimum").set_defaults(func=cmd_low)

    p = sub.add_parser("history", help="show recent movements")
    p.add_argument("sku", nargs="?")
    p.add_argument("--limit", type=positive_int, default=20)
    p.set_defaults(func=cmd_history)

    p = sub.add_parser("export", help="export items as CSV")
    p.add_argument("-o", "--output", type=Path, help="output file (default: stdout)")
    p.set_defaults(func=cmd_export)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        with Inventory(args.db) as inv:
            return args.func(inv, args)
    except InventoryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
