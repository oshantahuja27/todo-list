import tempfile
import unittest
from datetime import date
from pathlib import Path

from todolib.cli import build_parser, run
from todolib.dates import describe, next_due, parse_day
from todolib.models import TodoList
from todolib.store import Store
from todolib.views import Paint, pick, sort_items

TODAY = date(2026, 12, 24)


class DatesTest(unittest.TestCase):
    def test_parse(self):
        cases = {
            "today": "2026-12-24",
            "tmr": "2026-12-25",
            "fri": "2026-12-25",
            "thursday": "2026-12-31",
            "3d": "2026-12-27",
            "+2w": "2027-01-07",
            "2027-02-01": "2027-02-01",
        }
        for text, want in cases.items():
            self.assertEqual(parse_day(text, TODAY).isoformat(), want, text)
        for bad in ("soon", "monkey", "2026-02-30"):
            with self.assertRaises(ValueError):
                parse_day(bad, TODAY)

    def test_month_end(self):
        self.assertEqual(next_due(date(2027, 1, 31), "monthly"), date(2027, 2, 28))
        self.assertEqual(next_due(date(2026, 12, 5), "monthly"), date(2027, 1, 5))

    def test_describe(self):
        self.assertEqual(describe(date(2026, 12, 20), TODAY), "4 days late")
        self.assertEqual(describe(date(2026, 12, 26), TODAY), "sat")


class ListTest(unittest.TestCase):
    def setUp(self):
        self.todos = TodoList()

    def test_marks(self):
        todo = self.todos.add("buy milk #Home #home +shop !high @tmr", TODAY)
        self.assertEqual(
            (todo.text, todo.tags, todo.project, todo.priority, todo.due),
            ("buy milk", ["home"], "shop", "high", "2026-12-25"),
        )

    def test_plain_symbols_stay(self):
        self.assertEqual(self.todos.add("1 + 1 # wow !", TODAY).text, "1 + 1 # wow !")

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.todos.add("#tag !high", TODAY)

    def test_edit_keeps_the_rest(self):
        todo = self.todos.add("call bank #money", TODAY)
        self.todos.edit(todo.id, "!low", TODAY)
        self.assertEqual((todo.text, todo.tags, todo.priority), ("call bank", ["money"], "low"))
        self.todos.edit(todo.id, "call the bank", TODAY)
        self.assertEqual((todo.text, todo.tags), ("call the bank", ["money"]))

    def test_repeat_skips_missed(self):
        todo = self.todos.add("gym *weekly @2026-12-01", TODAY)
        again = self.todos.finish(todo.id, TODAY)
        self.assertEqual((again.due, again.done, todo.done), ("2026-12-29", False, True))
        self.assertIsNone(self.todos.finish(todo.id, TODAY))

    def test_ids_not_reused_after_clear(self):
        first = self.todos.add("one", TODAY)
        self.todos.finish(first.id, TODAY)
        self.assertEqual(self.todos.clear_done(), 1)
        self.assertEqual(self.todos.add("two", TODAY).id, 2)

    def test_filter_and_sort(self):
        for raw in ("later @5d", "late @2026-12-20", "someday", "now !high @today"):
            self.todos.add(raw, TODAY)
        order = [t.text for t in sort_items(self.todos.items)]
        self.assertEqual(order, ["late", "now", "later", "someday"])
        self.assertEqual([t.text for t in pick(self.todos.items, TODAY, when="late")], ["late"])
        self.assertEqual(len(pick(self.todos.items, TODAY, when="week")), 3)


class CliTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "t.json"

    def go(self, *words):
        return run(build_parser().parse_args(words), Store(self.path), TODAY, Paint(False))

    def test_flow(self):
        self.go("add", "buy", "flour", "+shop")
        self.go("add", "read", "book")
        self.assertIn("buy flour", self.go("list", "--project", "shop"))
        self.go("done", "1")
        self.assertNotIn("buy flour", self.go())
        self.assertIn("done 1", self.go("stats"))
        self.assertEqual(self.go("undo"), "undid done buy flour")
        self.assertIn("buy flour", self.go())

    def test_bad_id_changes_nothing(self):
        self.go("add", "one")
        with self.assertRaises(ValueError):
            self.go("remove", "1", "99")
        self.assertIn("one", self.go())

    def test_undo_runs_out(self):
        self.go("add", "one")
        self.go("undo")
        self.assertEqual(self.go(), "nothing here")
        self.assertEqual(self.go("undo"), "nothing to undo")

    def test_export(self):
        self.go("add", "pay, rent", "#money", "@tmr")
        self.assertEqual(self.go("export", "md"), "- [ ] pay, rent #money (due 2026-12-25)")
        self.assertIn('"pay, rent"', self.go("export", "csv"))


if __name__ == "__main__":
    unittest.main()
