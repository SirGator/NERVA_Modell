from copy import deepcopy
from unittest import TestCase

from .inputs import BASE
from .measures import describe, pairs
from .priming import REVISION, cases
from .trials import read, verify


class PairedMeasures(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(BASE / "results" / "priming.json.gz")[:32]

    def test_components_and_controls(self):
        verify(self.rows, [29010], cases(), revision=REVISION)
        results = {r["name"]: r for r in describe(self.rows)}
        for r in results.values():
            self.assertEqual(r["n"], 1)
            self.assertAlmostEqual(r["kept"] + r["lost"], r["acquire"])
            self.assertAlmostEqual(r["kept"] + r["gained"], r["old"])
            self.assertAlmostEqual(r["kept"] + r["lost"] + r["gained"] + r["missed"], 1)
        self.assertIsNone(results["frozen"]["retention"])
        self.assertEqual(results["no_motor"]["both"], 0)
        self.assertEqual(results["pulse"]["second_off"], 0)
        self.assertEqual(results["pulse"]["second_on_time"], 8)
        self.assertEqual(results["old"] | {"name": "short_pause"}, results["short_pause"])

    def test_rejects_mixed_conditions_and_duplicates(self):
        with self.assertRaises(ValueError):
            pairs(self.rows[1:3])
        with self.assertRaises(ValueError):
            pairs(self.rows[:2] * 2)
        for key in ["seed", "engine", "revision"]:
            rows = deepcopy(self.rows[:2])
            rows[1]["description"][key] = None
            with self.assertRaises(ValueError):
                pairs(rows)
        rows = deepcopy(self.rows[:2])
        rows[1]["records"][0]["response"]["practice"].pop()
        with self.assertRaises(ValueError):
            pairs(rows)
