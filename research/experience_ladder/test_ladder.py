import unittest

from .analysis import codes, track
from .study import design, request


class TestLadder(unittest.TestCase):
    def test_orders(self):
        for s in design("pilot"):
            job, tags = request(s)
            for f, (_, item, omit) in zip(job["frames"], tags, strict=True):
                counts = [sum(t == at for _, t in f["pulses"]) for at in (1000, 3000)]
                if any(counts):
                    self.assertEqual(counts, [28, 28] if omit else [32, 32])
                self.assertEqual(f["probe"], item is not None)
                self.assertFalse(f["probe"] and f["drive"])

    def test_exclusivity_and_history(self):
        # A first fires on response 0. A lost carrier is never restored.
        h = [[[0] * 4, [0] * 4] for _ in range(6)]
        h[1] = [[1, 0, 0, 0], [1, 0, 0, 0]]
        h[2] = [[1, 2, 0, 0], [1, 2, 0, 0]]
        h[3] = [[1, 2, 5, 0], [1, 2, 4, 0]]
        h[4] = [[1, 2, 4, 8], [1, 2, 4, 8]]
        h[5] = h[4]
        _, steps = track({"id": "test"}, "time", h)
        self.assertEqual([r["joint"] for r in steps], [0, 1, 1, 0, 0, 0])
        self.assertEqual(steps[5]["untrained_allowed"], 1)
        self.assertEqual(steps[5]["r0"], 0)
        h[0][1][0] = 1
        self.assertEqual(track({"id": "test"}, "time", h)[1][1]["g0"], 0)

    def test_clock_and_ports(self):
        a, b = codes([(1000, 4), (1999, 3), (2000, 3), (32000, 3)], {4})
        self.assertEqual(a, 8)
        self.assertEqual(b, 8 + (8 << 256) + (8 << (15 * 256)))
