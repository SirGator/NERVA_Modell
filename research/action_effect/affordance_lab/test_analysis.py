"""Cross-check full transition coverage against a local, non-GUI instance of the actual guest."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from . import analysis, capture, guest


class FixtureTests(unittest.TestCase):
    def test_guest_against_observer(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            library = guest.Library(folder)
            self.assertEqual(len(list(folder.glob("*/*.txt"))), 6)
            state = analysis.START
            seen = set()
            for phase, index, key in capture.schedule("reference"):
                if phase == "test":
                    seen.add((state, key))
                library.press(key)
                state = analysis.advance(state, key)
                f, d, p = state
                selected = library.entries[library.cursor]
                actual_folder = selected if selected.is_dir() else selected.parent
                self.assertEqual(actual_folder, sorted(folder.iterdir())[f])
                if d == -1:
                    self.assertTrue(selected.is_dir())
                else:
                    self.assertEqual(selected, sorted(actual_folder.iterdir())[d])
                if p == -1:
                    self.assertEqual(library.pages, [])
                else:
                    self.assertEqual(selected.read_text().split("\f")[p], library.pages[library.page])
                if phase == "main" and index == 64:
                    self.assertEqual(state, analysis.START)
            self.assertEqual(len(seen), 84)
            self.assertEqual(state, analysis.START)

    def test_all_keys_both_effective_and_ineffective(self):
        states = set(analysis.states())
        self.assertEqual(len(states), 21)
        for key in capture.KEYS:
            edges = [(s, analysis.advance(s, key)) for s in states]
            self.assertTrue(all(t in states for s, t in edges))
            self.assertTrue(any(s != t for s, t in edges))
            self.assertTrue(any(s == t for s, t in edges))

    def test_arbitrary_key_or_bad_hardware_rejected(self):
        with self.assertRaises(ValueError):
            capture.lab.tap(None, "home")
        receipt = {"event": {"key": "up", "hardware": 116},
                   "reports": [["up"], []], "elapsed_us": 1000}
        self.assertFalse(analysis.receipt(receipt, "up"))

    def test_exact_expectation_preserves_duplicate_targets(self):
        edges = {(s, k): ("2" if k == "move" else s)
                 for s in ("1", "2") for k in ("move", "hold")}
        result = analysis.uniform_table(edges, "1", 2)
        self.assertEqual((result["words"], result["visible_sum"], result["states_sum"]), (4, 3, 7))

    def test_failure_retains_the_planned_denominators(self):
        sessions = [{"arm": arm, "failure": "TimeoutError", "records": [], "tonic": {},
                     "effects": []} for arm in capture.ARMS]
        tables, gate = analysis.analyze({"sessions": sessions, "seed": capture.SEED,
                                         "threshold": capture.room.THRESHOLD, "sources": capture.sources()})
        self.assertFalse(gate["physical_passed"] or gate["sensor_passed"])
        self.assertEqual([r["n"] for r in tables["summary.csv"]], [64, 64])
        self.assertEqual(len(tables["tests.csv"]), 84)
