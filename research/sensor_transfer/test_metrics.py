import copy
import unittest

from .charge import ONE, code
from .metrics import incoming, paired, validate, verdict
from .study import HERE, design, lab, tag


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = lab.load(HERE / "results" / "pilot.json.gz")
        cls.first = {
            tag(r["job"]): r["data"]
            for r in archive["records"].values()
            if r["job"]["seed"] == 87101
        }

    def test_assignment(self):
        self.assertEqual(len(design("pilot")), 31)
        self.assertEqual(len(design("replication")), 90)
        paired(self.first)
        bad = copy.deepcopy(self.first)
        bad["carry-1-shuffled"]["geometry"]["slot_sign_hash"] += 1
        with self.assertRaises(ValueError):
            paired(bad)

    def test_gate_requires_both_controls(self):
        scores = {"carry-1": 4, "base-1": 2, "carry-1-shuffled": 2, "carry-1-frozen": 4}
        self.assertTrue(verdict(scores)["gate"])
        for arm in ("base-1", "carry-1-shuffled"):
            self.assertFalse(verdict({**scores, arm: 3})["gate"])

    def test_histogram_and_frozen(self):
        d = copy.deepcopy(self.first["strong-8"])
        t = d["probes"][0]
        incoming(t, d["geometry"], 16)
        t["histogram"][0] -= 1
        t["histogram"][3] += 1
        with self.assertRaises(ValueError):
            incoming(t, d["geometry"], 16)
        frozen = copy.deepcopy(self.first["carry-1-frozen"])
        frozen["ticks"][1]["changes"] = 1
        with self.assertRaises(ValueError):
            validate(frozen)

    def test_equal_input(self):
        active = [0, 1, 2, 3]
        q = ONE // 4
        clustered = [[(0, q)] for _ in active]
        separate = [[(i, q)] for i in active]
        a = code(clustered, active)
        b = code(separate, active)
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[0], {0})
        self.assertFalse(b[0])
