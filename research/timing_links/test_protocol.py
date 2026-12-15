"""Small boundary checks independent of archived outcomes."""

import unittest
from itertools import chain

from link_learning.schedule import assignments, request

from .analysis import readout
from .study import design, protocol


class Timing(unittest.TestCase):
    def test_open_gap_and_inclusive_edges(self):
        groups = [sum(1 << j for j in range(16 * i, 16 * i + 16)) for i in range(16)]
        spikes = [
            (1800, 64),
            (1800, 64),
            (3200, 65),
            (2000, 66),
            (3100, 67),
            (3201, 68),
            (3299, 69),
            (3300, 70),
            (4700, 71),
        ]
        (local, _, _), masks = readout(spikes, groups, 0, 700)
        self.assertEqual(local, [0, -1, -1])
        self.assertEqual([x.bit_count() for x in masks], [4, 2, 0])
        self.assertEqual(readout(spikes, groups, 0, 0)[0][0], [-1, -1, -1])
        tied = spikes + [(2500, c) for c in range(80, 84)]
        self.assertEqual(readout(tied, groups, 0, 700)[0][0][0], -1)
        self.assertEqual(readout(tied, groups, 0, 0)[0][0][0], 1)

    def test_shift_is_only_a_change_of_readout(self):
        groups = [sum(1 << j for j in range(16 * i, 16 * i + 16)) for i in range(16)]
        spikes = [
            (t, j)
            for t, start in ((2800, 64), (4600, 128), (6400, 192))
            for j in range(start, start + 4)
        ]
        self.assertEqual(readout(spikes, groups, 0, 700)[0][0], [0, 0, -1])
        self.assertEqual(readout(spikes, groups, 0, 700, 1800)[0][0], [0, 0, 0])

    def test_isolation(self):
        s = {"seed": 83000, "family": 8300, "arm": "learn"}
        original, tags = request(83000, 8300, "learn")
        self.assertEqual(protocol(dict(s, condition="base"))[0]["job"], original)
        for cond, training in [("jitter_train", True), ("jitter_test", False)]:
            job, tags2 = protocol(dict(s, condition=cond))
            self.assertEqual(tags, tags2)
            for x, y in zip(original["frames"], job["job"]["frames"], strict=True):
                if training == x["probe"] or not x["pulses"]:
                    self.assertEqual(x, y)
                else:
                    self.assertNotEqual(x, y)
        groups = assignments(8300)[0]
        self.assertEqual(sorted(chain.from_iterable(chain.from_iterable(groups))), list(range(256)))

    def test_controls(self):
        s = {"seed": 83000, "family": 8300, "condition": "compound"}
        job, tags = protocol(dict(s, arm="learn"))
        for arm in ("frozen", "break1", "scramble", "swap1"):
            ctrl, _ = protocol(dict(s, arm=arm))
            for tag, x, y in zip(tags, job["job"]["frames"], ctrl["job"]["frames"], strict=True):
                if tag:
                    self.assertEqual(x, y)
                self.assertEqual(x["pulses"][-2:], y["pulses"][-2:])
                self.assertEqual([t for t, _ in x["pulses"]], [t for t, _ in y["pulses"]])
        self.assertEqual(len({x["id"] for x in design()}), 640)


if __name__ == "__main__":
    unittest.main()
