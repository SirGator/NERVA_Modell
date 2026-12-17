"""Audit the topology and inputs without depending on the native motor binary."""

from collections import Counter
import csv
from itertools import product
import unittest

from . import fixture, study


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture.fixtures()

    def test_graph_complete_and_published(self):
        _, _, states, _, pairs, _, rows = self.data
        self.assertEqual(len(rows), 23 * 2 * 3)
        self.assertEqual(len({p.center for p in pairs}), 15)
        self.assertEqual(len({p.center for p in study.centers(self.data)}), 12)
        with (fixture.OUT / "topology.csv").open() as source:
            self.assertEqual([{k: v for k, v in x.items() if v} for x in csv.DictReader(source)],
                             [{k: str(v) for k, v in x.items()} for x in rows])
        seen = {"1/1", "2/1", "2", "3/1", "3", "1/2"}
        new = [p for p in pairs if p.panel == "twin" and states[p.center] not in seen]
        self.assertEqual(len(new), 7)

    def test_only_real_independent_exposure_and_no_probe_label(self):
        (measured, _, _, _, _, _, _) = self.data
        _, original, episodes = measured["original"]
        for pair in study.centers(self.data):
            for seed in fixture.SEEDS:
                active = dict(study.requests(seed, pair, "learned", self.data))
                frozen = dict(study.requests(seed, pair, "frozen", self.data))
                for n, key in enumerate(study.schedule(seed), 1):
                    payload = active[f"acquire-{n}"]
                    self.assertEqual(payload, frozen[f"acquire-{n}"])
                    self.assertEqual(payload,
                                     {"op": "experience", "motor": study.binding(seed).index(key),
                                      "tonic": original[pair.center], "pulses": episodes[pair.center, key][1]})
                for tag, payload in active.items():
                    if payload["op"] == "probe":
                        self.assertEqual(set(payload) - {"relay"}, {"op", "tonic", "trace_motor", "trace"})
                self.assertEqual(active["intact-0"], active["repeat_anchor"])
                self.assertEqual(active["intact-0"]["tonic"], active["intact-1"]["tonic"])
                self.assertNotEqual(active["intact-0"]["trace"], active["intact-1"]["trace"])
                self.assertEqual(active["swapped-0"]["trace"], active["intact-1"]["trace"])
                self.assertEqual(active["swapped-0"]["trace_motor"], active["intact-0"]["trace_motor"])
                self.assertEqual(active["intact-1"] | {"relay": False}, active["cut-1"])

    def test_balanced_actions_and_dose_permutation(self):
        for seed in fixture.SEEDS:
            keys = list(study.schedule(seed))
            self.assertEqual(len(keys), 32)
            for i in range(0, 32, 4):
                self.assertCountEqual(keys[i:i + 4], fixture.KEYS)
        _, _, _, routes, _, _, rows = self.data
        panel = [r for r in rows if r["view"] == "original" and r["panel"] != "extra"]
        self.assertCountEqual(((r["trace"], r["incoming"]) for r in panel),
                              ((r["donor_trace"], r["incoming"]) for r in panel))
        self.assertEqual(sum(r["duplicate"] for r in panel), 6)
        for pair, p in product(study.centers(self.data), (0, 1)):
            prior, current, other = pair.directions()[p]
            edges = routes["original"]
            self.assertNotEqual(edges[current, prior][0], edges[current, other][0])
            self.assertEqual(edges[current, other][0] == edges[prior, current][0], pair.panel == "repeat")

    def test_signed_trace_changes_rejected(self):
        transitions = self.data[0]["original"][2].copy()
        pair = study.centers(self.data)[0]
        key, pulses = self.data[3]["original"][pair.left, pair.center]
        transitions[pair.left, key] = pair.center, pulses[:-1]
        with self.assertRaises(ValueError):
            fixture.edges_for(transitions)
