"""Factor matching, sensory collisions, hierarchy invariance, and motor-only selection."""

from dataclasses import replace
import os
from pathlib import Path
import unittest
import numpy as np
from . import choice, experiment as ex, hierarchy as h, score


class Study(unittest.TestCase):
    def test_isolation_and_balance(self):
        for seed in ex.SEEDS:
            w = ex.world(seed)
            self.assertFalse(set(w["old"]) & set(w["new"]))
            self.assertLessEqual(set(w["change"]), set(w["old"]))
            self.assertEqual(len(set(w["old"] + w["new"])), 256)
            for s in w["order"]:
                a, b, c, d = [w["labels"][i] for i in ex.square(s)]
                self.assertTrue(a == d and b == c and a != b)
        self.assertEqual(len({t.tag for t in ex.settings()}), 114)

    def test_matched_events(self):
        seed = 12105
        t = ex.Setting()
        ref = ex.request(seed, t)
        for condition in ex.settings():
            actual = ex.request(seed, condition)
            if condition.blind:
                self.assertEqual(len(set(actual["probes"])), 16)
                continue
            self.assertEqual(actual["probes"], ref["probes"])
            self.assertEqual(actual["blocks"][2:], ref["blocks"][2:])
            self.assertEqual(len(actual["blocks"][1]), 128)
            self.assertEqual(actual["blocks"][0][:128], ref["blocks"][0][:128])
            self.assertEqual(len(actual["planes"]) * condition.bins**2, condition.cells)

    def test_teacher_and_control(self):
        a = h.protocol(12201, "aligned", "rule")
        b = h.protocol(12201, "cross", "rule")
        c = h.protocol(12201, "single", "random")
        self.assertEqual(a["lessons"], b["lessons"])
        self.assertEqual(c["probes"], b["probes"])
        self.assertEqual(sum(a["exposure"], []), sum(c["exposure"], []))
        for seed in h.SEEDS:
            first, second, old, new = h.partition(seed)
            targets = h.labels(seed, "rule")
            self.assertEqual(len(set(first + second + old + new)), 256)
            self.assertEqual(
                [sum(targets[i] for i in part) for part in (first, second, old, new)], [32] * 4
            )

    def test_exc_and_error(self):
        self.assertEqual(
            choice.selection([0, 1, 2, 3, 4, 5, 6, 7]).tolist(), [-1, 0, 1, -1, -1, 0, 1, -1]
        )
        for seed in choice.SEEDS:
            cfg = choice.task(seed)
            initial = h.protocol(seed, "aligned", "rule")
            self.assertEqual(cfg["probes"], initial["probes"])
            self.assertEqual(cfg["exposure"], initial["exposure"])
            n = sum(
                x != y
                for x, y in zip(sum(cfg["lessons"], []), sum(initial["lessons"], []), strict=True)
            )
            self.assertEqual(n, 16)
            a, b, u, v = h.partition(seed)
            self.assertTrue(set(choice.exceptions(seed)) <= set(a + b))
            self.assertFalse(set(choice.exceptions(seed)) & set(u + v))

    @unittest.skipUnless(os.environ.get("NERVA_LAB"), "native binary")
    def test_native_samples(self):
        binary = Path(os.environ["NERVA_LAB"])
        seed = 12101
        specs = [
            ex.Setting(),
            replace(ex.Setting(), blind=True),
            replace(ex.Setting(), joint=False),
            ex.Setting(bins=16),
        ]
        rows = [(t, ex.request(seed, t, all_probes=True)) for t in specs]
        for t, r in zip(specs, ex.query(binary, rows), strict=True):
            m, info, pred = score.score(seed, t, r, all_probes=True)
            self.assertEqual(info["audits"], 1280)
            if t.blind:
                self.assertEqual(m["retained"], 0.5)
            if t.bins == 16:
                self.assertEqual(m["retained"], 1.0)
            self.assertEqual(pred.shape, (5, 256))
        episodes = choice.collect(binary, [12301])
        picked = choice.decode_record(12301, episodes["12301"])
        self.assertTrue(np.all(picked["inhibited"][choice.exceptions(12301)] >= 0))


if __name__ == "__main__":
    unittest.main()
