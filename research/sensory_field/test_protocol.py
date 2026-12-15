"""Small protocol invariants independent of QEMU and the release build."""
import unittest

from .capture import KEYS, TEST, TRAIN, VIEWS
from .inputs import PAIRS, read, setup
from .online import choose
from .report import ROOT, groups, summarize
from .study import experiment, fired, hit, preference


class ProtocolTest(unittest.TestCase):
    def test_silence_ties_and_first_arrival_boundary(self):
        self.assertEqual(hit(set(), [{1}, {2}], 0), 0)
        self.assertEqual(hit({1}, [{1}, {1}], 0), 0)
        self.assertEqual(hit({1}, [{1}, {1, 2}], 0), 1)
        w = dict(spikes=[[1099, 64], [2100, 65], [2101, 66], [2100, 192]])
        self.assertEqual(fired(w, 64, 192, 1100, 2101), {65})
        self.assertEqual(preference({"v": [{1, 2}, {2}], "u": [{1}, {2}]}), 1)

    def test_no_forced_choice(self):
        self.assertIsNone(choose(dict(spikes=[])))
        self.assertIsNone(choose(dict(spikes=[[2500, 320], [2500, 321], [16000, 320]])))
        self.assertEqual(choose(dict(spikes=[[2500, 320], [3500, 326], [1100, 321]])), 2)

    def test_only_training_stimuli_are_plastic(self):
        data = {(v, k): (v, k) for v in VIEWS for k in KEYS + "-"}
        for arm, expected in (("regulated", 56), ("freeze_bc", 20), ("frozen", 0)):
            exposed = []

            def send(op, **payload):
                if op == "step" and payload["plastic"] and payload.get("stimulus"):
                    exposed.append(payload["stimulus"])
                return {}

            experiment(send, 5, arm, dict(width=32, height=8), data, dict(regular=.25))
            self.assertEqual(len(exposed), expected)
            self.assertTrue(all(v in TRAIN and v not in TEST and k in PAIRS for v, k in exposed))

    def test_branch_controls_isolate_the_treatment(self):
        def config(arm):
            return setup(42, arm, dict(width=16, height=12), dict(repeated=.2))
        baseline = config("repeated")
        self.assertTrue(baseline["branches"])
        self.assertEqual(config("repeated_no_gain"), dict(baseline, regulated=False))
        self.assertEqual(config("repeated_no_gain_frozen"), dict(baseline, regulated=False))
        self.assertEqual(config("repeated_no_gain_fixed_eye"),
                         dict(baseline, regulated=False, afferent_learning=False))

    def test_archive_has_an_unchanged_control_and_pure_shift(self):
        for name in ("stimuli", "still"):
            size, data = read(ROOT / (name + ".json.gz"))
            width = size["width"]

            def relative(packet):
                changes = packet["changes"]
                x = min(i % width for i, _ in changes)
                y = min(i // width for i, _ in changes)
                return [(i-y*width-x, d) for i, d in changes]

            for key in KEYS:
                self.assertEqual(relative(data["base", key]), relative(data["move", key]))
            self.assertTrue(all(not data[v, "-"]["changes"] for v in VIEWS))

    def test_archived_scores_and_paired_seeds(self):
        rows = summarize(groups(ROOT))
        self.assertEqual(sum(r["trials"]//36 for r in rows), 652)
        for r in rows:
            self.assertEqual((r["better"]+r["tie"]+r["worse"])*36, r["trials"])
            self.assertLessEqual(r["kept_A"], r["early_A"])
            self.assertLessEqual(r["kept_six"], r["all_six"])
            self.assertLessEqual(r["tissue"]+r["silent"], r["trials"])


if __name__ == "__main__":
    unittest.main()
