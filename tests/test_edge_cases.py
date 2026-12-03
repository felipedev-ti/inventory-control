import contextlib
import csv
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from invctl.cli import main
from invctl.db import Inventory, InventoryError


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory(":memory:")

    def tearDown(self):
        self.inv.close()

    def test_negative_minimum_is_rejected(self):
        with self.assertRaises(InventoryError) as ctx:
            self.inv.add_item("A", "Item A", min_quantity=-1)
        self.assertIn("negative", str(ctx.exception))

    def test_empty_sku_or_name_is_rejected(self):
        for sku, name in (("", "Item"), ("A", "   ")):
            with self.subTest(sku=sku, name=name):
                with self.assertRaises(InventoryError):
                    self.inv.add_item(sku, name)

    def test_duplicate_error_message_is_clear(self):
        self.inv.add_item("A", "Item A")
        with self.assertRaises(InventoryError) as ctx:
            self.inv.add_item("A", "Other")
        self.assertIn("already exists", str(ctx.exception))


class CliEdgeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.db = Path(self._tmp.name) / "test.db"

    def cli(self, *args):
        return run_cli("--db", str(self.db), *args)

    def test_negative_min_is_rejected_by_parser(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            main(["--db", str(self.db), "add", "A", "Item A", "--min", "-5"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("must not be negative", err.getvalue())

    def test_history_limit(self):
        self.cli("add", "A", "Item A")
        for _ in range(3):
            self.cli("in", "A", "1")
        _, out, _ = self.cli("history", "A", "--limit", "2")
        # header + separator + 2 rows
        self.assertEqual(len(out.strip().splitlines()), 4)

    def test_export_content(self):
        self.cli("add", "B", "Banana", "--min", "1")
        self.cli("add", "A", "Apple", "--min", "5")
        self.cli("in", "A", "2")
        target = Path(self._tmp.name) / "stock.csv"
        code, _, _ = self.cli("export", "-o", str(target))
        self.assertEqual(code, 0)
        with open(target, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["sku"] for r in rows], ["A", "B"])  # sorted by name
        self.assertEqual(rows[0]["quantity"], "2")
        self.assertEqual(rows[0]["status"], "LOW")

    def test_env_var_database_is_used(self):
        with mock.patch.dict(os.environ, {"INVCTL_DB": str(self.db)}):
            code, _, _ = run_cli("add", "A", "Item A")
        self.assertEqual(code, 0)
        self.assertTrue(self.db.exists())

    def test_module_smoke(self):
        result = subprocess.run(
            [sys.executable, "-m", "invctl", "--version"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("invctl", result.stdout)


if __name__ == "__main__":
    unittest.main()
