import copy
from functools import partial
from itertools import product
import json
import unittest

from .. import language
from ..engine import Inconclusive, digest
from . import bench, session
from .grammar import NUMBERS, LISTS
from .learner import extend_lists, infer, investigate, learn, restore, recall


class Revision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = json.loads(json.dumps(session.seed()))
        cls.revised = json.loads(json.dumps(session.resume(cls.initial)))
        cls.rules = session.library(cls.revised)

    def test_same_memory_two_outcomes(self):
        self.assertEqual(self.revised["parent"], digest(self.initial))
        self.assertEqual(recall(NUMBERS, self.initial["trays"]), "y")
        self.assertEqual(recall(LISTS, self.initial["ruler"]), "first")
        self.assertNotEqual(self.rules["grid"], self.rules["steps"])
        for task, source, space in (("grid", "trays", NUMBERS), ("steps", "trays", NUMBERS),
                                    ("ruler", "ruler", LISTS)):
            old = self.initial[source]
            new = self.revised[task]
            self.assertEqual(old["records"], new["records"][:len(old["records"])])
            self.assertTrue(new["expansions"])
            self.assertTrue(any(row["predicted"] != row["observed"] for row in new["records"]))
            self.assertNotIn(self.rules[task], space.layer(0))
            # Independent exact check of the actual spiking readout.
            programs, _, spikes = restore(space, new)
            matches = [i for i, p in enumerate(programs) if all(
                space.evaluate(p, r["input"]) == r["observed"] for r in new["records"])]
            self.assertEqual(spikes, matches)

    def test_transfer(self):
        for x, y in product(range(20), repeat=2):
            for name, staggered in (("grid", False), ("steps", True)):
                self.assertEqual(language.number(self.rules[name], (x, y)),
                                 bench.count((x, y), staggered=staggered, reverse=True))
        for xs in product((-10, -5, 0, 5, 10), repeat=4):
            self.assertEqual(language.sequence(self.rules["ruler"], xs), max(xs))
            self.assertEqual(language.sequence(self.rules["inverted"], xs), min(xs))

    def test_reverse_scan(self):
        low = learn(LISTS, product((-2, 0, 1), repeat=2),
                    partial(bench.scan, bottom=True), self.initial["ruler"])
        with self.assertRaises(Inconclusive):
            infer(LISTS, low, (4, -7, 9))
        fixed = investigate(LISTS, low, extend_lists(low), partial(bench.scan, bottom=True))
        self.assertEqual(infer(LISTS, fixed, (4, -7, 9)), -7)
        self.assertTrue(all(max(r["input"]) <= 2 for r in fixed["records"]))
        self.assertEqual(infer(LISTS, fixed, (5, 6, 9)), 5)
        self.assertGreater(len(fixed["records"]), len(low["records"]))

    def test_replay_never_requeries_the_world(self):
        observed = []
        def experiment(pair):
            observed.append(pair)
            return bench.count(pair)
        resumed = learn(NUMBERS, product(range(4), repeat=2), experiment, self.initial["trays"])
        self.assertEqual(len(observed), 12)
        self.assertTrue(all(x != 1 for x, _ in observed))
        self.assertEqual(digest(resumed), digest(self.revised["grid"]))

    def test_refuse_invalid_memory_or_missing_evidence(self):
        prior = self.initial["trays"]
        with self.assertRaises(Inconclusive):
            learn(NUMBERS, [(2, 3)], bench.count, prior, frozen=True)
        with self.assertRaises(Inconclusive):
            learn(NUMBERS, [(2, 3)], bench.count, prior, limit=0)
        changed = copy.deepcopy(prior)
        changed["records"][0]["observed"] = 100
        with self.assertRaises(ValueError):
            learn(NUMBERS, [(2, 3)], bench.count, changed)
        with self.assertRaises(ValueError):
            recall(LISTS, prior)
