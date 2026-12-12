import itertools
from pathlib import Path
import tempfile
import unittest

from . import delayed


class DelayedTests(unittest.TestCase):
    def test_exact_quartet_bound_and_one_error(self):
        for choices in itertools.product(([], ["a"], ["d"]), repeat=4):
            r = delayed.quartet(choices)
            self.assertLessEqual(r["hits"] + max(r["changes"], r["collisions"]), 4)
            self.assertEqual(r["hits"] == 4, r["order"] == "adad")
            self.assertEqual(r["swapped"] == 4, r["order"] == "dada")
        self.assertEqual(delayed.quartet([["a"], ["d"], ["a"], ["a"]]),
                         dict(order="adaa", hits=3, swapped=1, changes=1, collisions=1))
        with self.assertRaises(ValueError):
            delayed.quartet([[], [], [], ["a", "d"]])

    def test_early_success_and_late_silence(self):
        responses = [[dict(keys=[letter])] + [dict(keys=[])]*7 for letter in "adad"]
        result = delayed.readings(responses)
        self.assertEqual(result["at"]["1"]["hits"], 4)
        self.assertEqual(result["at"]["8"]["hits"], 0)
        self.assertEqual(result["different_traces"], 2)
        self.assertEqual(result["actions"], 4)
        intact = dict(responses=responses)
        with self.assertRaisesRegex(ValueError, "blockade"):
            delayed.panel(dict(intact=intact, sham=intact, no_vision=dict(intact, ids=[1])))

    def test_action_controls(self):
        for arm in delayed.ARMS:
            self.assertEqual(delayed.feedback([], arm), [])
        self.assertEqual(delayed.feedback(["a"], "swapped"), ["d"])
        self.assertEqual(delayed.feedback(["d"], "nocopy"), [])
        self.assertEqual(delayed.feedback(["a"], "static"), ["a"])

    def test_activity_is_independent_of_correctness(self):
        baseline = delayed.activity([dict(keys=[], motor=[0, 0])]*180)
        one = delayed.activity([dict(keys=["d"], motor=[0, 1])]*180)
        both = delayed.activity([dict(keys=[k], motor=[5, 5]) for k in "ad"*90])
        self.assertEqual(both["tied_max"], 180)
        self.assertFalse(delayed.sustained(baseline, one))
        self.assertFalse(delayed.sustained(both, both))
        self.assertTrue(delayed.sustained(baseline, both))

    @unittest.skipUnless(delayed.probes.BINARY.exists(), "build intervene first")
    def test_complete_replay_and_tuple_checkpoints(self):
        cfg = dict(seed=61, cells=32, resolution=8, coding="poisson", rgb=False,
                   keyboard="ad", plastic=True, feedback=True, fanout=4,
                   architecture="cortical", distributed=True, verify=False)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            path = root / "screen.ppm"
            path.write_bytes(b"P6\n8 8\n255\n" + bytes(8*8*3))
            plan = dict(settings=cfg, history=[dict(frame=str(path), feedback=[])]*720,
                        checkpoints=delayed.POINTS, stimuli=[str(path)]*4, horizon=8,
                        pending=[[], ["a"], ["d"], []], regions=False, rate_correction=True)
            result = delayed.analyze("test", root, plan, [], False)
            self.assertEqual(result["checkpoints"]["60"]["pending"], ["a"])
            self.assertEqual(len(result["blocks"]), 4)
            self.assertEqual(result["checkpoints"]["720"]["no_pending"]["at"]["8"]["collisions"], 2)
