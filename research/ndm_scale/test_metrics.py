import copy
import math
import unittest
from itertools import combinations

from .audit import spike_log
from .contacts import choose
from .metrics import classify, ideal_bound, validate
from .study import HERE, lab


class Cases(unittest.TestCase):
    def test_strict_matching(self):
        templates = [{3, 4}, {4, 5}]
        for query in ({4}, set(), {7}):
            self.assertEqual(classify(query, templates, 0)[-1], 0)
        self.assertEqual(classify({3}, templates, 0)[-1], 1)
        self.assertEqual(classify({3}, templates, 1)[-1], 0)

    def test_triple_bound(self):
        for b in range(4, 10):
            for d in range(b):
                for m in range(b):
                    good = sum(
                        sum(s < m for s in row) >= 3 for row in combinations(range(b - 1), d)
                    )
                    self.assertLessEqual(
                        b * good / math.comb(b - 1, d), ideal_bound(b, d, m) + 1e-10
                    )

    def test_graph(self):
        rows = list(choose(86101, 256))
        self.assertEqual(len(rows), 256)
        for cell, selected, is_copy in rows:
            self.assertNotIn(cell, selected)
            self.assertEqual(len(set(selected)), 16 if is_copy else 64)
            self.assertLess(max(selected), 242)

    def test_corruption(self):
        data = lab.load(HERE / "results/raw.json.gz")["256-86101-8611-base"]
        validate(data)
        spike_log(data)
        for field in ("issued", "spikes"):
            edited = copy.deepcopy(data)
            edited["ticks"][1][field] = [] if field == "spikes" else None
            with self.assertRaises(ValueError):
                spike_log(edited)
        for section, key in (("ticks", "primary"), ("probes", "secondary")):
            edited = copy.deepcopy(data)
            edited[section][0][key].append(242)
            with self.assertRaises(ValueError):
                validate(edited)
