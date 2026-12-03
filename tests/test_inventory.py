import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from invctl.cli import main
from invctl.db import Inventory, InventoryError


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.inv = Inventory(":memory:")

    def tearDown(self):
        self.inv.close()

    def test_add_and_get(self):
        self.inv.add_item("GLV-01", "Gloves", min_quantity=5)
        item = self.inv.get("GLV-01")
        self.assertEqual((item.name, item.quantity, item.min_quantity), ("Gloves", 0, 5))

    def test_duplicate_sku_is_rejected(self):
        self.inv.add_item("A", "Item A")
        with self.assertRaises(InventoryError):
            self.inv.add_item("A", "Item A again")

    def test_stock_in_and_out(self):
        self.inv.add_item("A", "Item A")
        self.inv.move("A", 10)
        item = self.inv.move("A", -4)
        self.assertEqual(item.quantity, 6)

    def test_stock_cannot_go_negative(self):
        self.inv.add_item("A", "Item A")
        self.inv.move("A", 2)
        with self.assertRaises(InventoryError):
            self.inv.move("A", -3)
        self.assertEqual(self.inv.get("A").quantity, 2)

    def test_unknown_item(self):
        with self.assertRaises(InventoryError):
            self.inv.move("NOPE", 1)

    def test_low_stock(self):
        self.inv.add_item("A", "Item A", min_quantity=3)
        self.inv.add_item("B", "Item B", min_quantity=1)
        self.inv.move("A", 3)
        self.inv.move("B", 10)
        self.assertEqual([i.sku for i in self.inv.low_stock()], ["A"])

    def test_history_records_movements(self):
        self.inv.add_item("A", "Item A")
        self.inv.move("A", 5, "delivery")
        self.inv.move("A", -1, "used")
        history = self.inv.movements("A")
        self.assertEqual([m.delta for m in history], [-1, 5])
        self.assertEqual(history[1].note, "delivery")


class CliTests(unittest.TestCase):
    def run_cli(self, db, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--db", str(db), *args])
        return code, out.getvalue()

    def test_full_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            self.assertEqual(self.run_cli(db, "add", "A", "Item A", "--min", "2")[0], 0)
            self.run_cli(db, "in", "A", "5")
            code, text = self.run_cli(db, "out", "A", "4")
            self.assertEqual(code, 0)
            self.assertIn("warning", text)
            _, listing = self.run_cli(db, "list")
            self.assertIn("LOW", listing)

    def test_error_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = main(["--db", str(db), "out", "NOPE", "1"])
            self.assertEqual(code, 1)
            self.assertIn("unknown item", err.getvalue())


if __name__ == "__main__":
    unittest.main()
