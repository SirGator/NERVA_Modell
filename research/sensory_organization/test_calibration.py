from collections import Counter
from unittest import TestCase

from .calibration import TIMINGS, masks, permute, stimulus
from .trials import bank


class ActivitySelection(TestCase):
    def test_equal_unnamed_input_and_no_teacher(self):
        for seed in range(29900, 29906):
            a, b = [stimulus(seed, t) for t in TIMINGS]
            self.assertEqual(a["probes"], b["probes"])
            self.assertEqual(a["lessons"], [])
            self.assertEqual(a["at"], [0])
            self.assertEqual(a["probes"][-1], {"cue": ()})
            cues = {tuple(x["cue"]) for x in a["probes"][:-1]}
            self.assertEqual(len(cues), 48)
            self.assertTrue(all(len(set(p)) == 24 and min(p) >= 0 and max(p) < 128 for p in cues))
            self.assertFalse(cues.intersection(bank("still").values()))

    def test_time_and_direction_come_only_from_the_two_cells(self):
        links = {0: (401, 330), 1: (330, 401), 2: (320, 330), 3: (400, 401)}
        noise = [[] for _ in range(48)]
        noise[12] = [(330, 1200), (401, 480)]
        noise[15] = [(320, 480)]
        q = masks(links, noise)
        self.assertEqual(q["onset"], [0, 2])
        self.assertEqual(q["pair"], [0])
        self.assertEqual(q["back"], [1])
        self.assertEqual(q["early"], [])
        self.assertEqual(q["shift"], [])
        noise[11] = [(320, 480)]
        self.assertEqual(masks(links, noise)["shift"], [2])
        noise[0] = [(330, 1200), (401, 480)]
        self.assertEqual(masks(links, noise)["early"], [0])

    def test_control_preserves_receiver_and_presynaptic_sign(self):
        edges = {i: (240 + i, 360 + i // 10) for i in range(60)}
        chosen = [i for i in edges if i % 3 == 0]

        def profile(indices):
            return Counter((edges[i][1], edges[i][0] % 5 == 4) for i in indices)

        control = permute(edges, chosen, 121)
        self.assertEqual(control, permute(edges, chosen, 121))
        self.assertNotEqual(control, chosen)
        self.assertEqual(profile(chosen), profile(control))
        self.assertEqual(len(set(control)), len(chosen))
