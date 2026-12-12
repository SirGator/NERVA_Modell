"""Small synthetic checks for H129, without archived data or a guest."""
from collections import Counter
from itertools import permutations
import unittest

import numpy as np

from . import binding_exposure as b


def example(key, column, value, own=True, arm="aligned", episode=0):
    a = np.zeros(2*b.PIXELS, np.float32)
    a[-1] = value
    info = dict(key=key, arm=arm, episode=episode, column=column, own=own, id=f"{arm}.{episode}.{key}")
    return b.Sample(info, a, a.astype(np.int32))


class ExposureTest(unittest.TestCase):
    def test_exact_relabeling(self):
        counts = np.asarray([[1, 0, 3], [2, 1, 0], [4, 0, 1], [1, 0, 0], [0, 2, 0]])
        brute = Counter(sum(counts[p, j] for j, p in enumerate(assignment))
                        for assignment in permutations(range(5), 3))
        actual = b.permutation(counts)
        self.assertEqual(list(actual), [brute[k] for k in range(counts.sum()+1)])

    def test_shared_renaming_preserves_repeated_answers(self):
        x = b.classify([example("l", 0, 1)], example("l", 0, 1, False, episode=1))
        score = b.score([x]*4, "rates_any")
        null = score["relabel"]
        self.assertEqual(null["assignments"], 14_250_600)
        self.assertEqual(null["fraction"], 1/29)
        self.assertEqual(null["histogram"][1:4], [0, 0, 0])

    def test_tied_labels_and_position(self):
        q = example("l", 0, 2, False, episode=3)
        prior = [example("p", 0, 1), example("p", 0, 3, episode=1)]
        vote = b.classify(prior, q)["rates_any"]
        self.assertEqual((vote["prediction"], vote["target_count"]), ("p", 0))
        result = b.classify(prior+[example("l", 2, 3)], q)
        self.assertIsNone(result["rates_any"]["prediction"])
        self.assertEqual(result["rates_column"]["prediction"], "p")
        self.assertEqual(result["rates_column"]["distance"], 1)

    def test_all_channels_and_unknown_cursor(self):
        q = example("s", None, 2, False, episode=4)
        result = b.classify([example("l", None, 1), example("s", 2, 2)], q)
        self.assertIsNone(result["spikes_column"]["prediction"])
        self.assertEqual(result["spikes_any"]["prediction"], "s")
        self.assertEqual(b.score([result], "rates_column")["empty_pool"], 1)

    def test_forbidden_examples(self):
        q = example("w", 1, 1, False, episode=1)
        for ref in (q, example("w", 1, 1, arm="crossed"), example("w", 1, 1, episode=1),
                    example("w", 1, 1, episode=2)):
            with self.assertRaises(ValueError):
                b.classify([ref], q)

    def test_observed_counts_and_feedback(self):
        net = dict(bins=[dict(copy=[False]*29, planes=[1, 3, 2], visual=6) for _ in range(b.TICKS)],
                   visual_trace=[[[0, 1], [b.PIXELS, 3], [b.CHANNELS-1, 2]] for _ in range(b.TICKS)])
        spikes = b.received(net, [])
        self.assertEqual((spikes[0], spikes[-1], int(spikes.sum())), (96, 64, 160))
        with self.assertRaises(ValueError):
            b.received(net, ["d"])
        net["bins"][0]["copy"][b.PORTS.index("d")] = True
        self.assertTrue(np.array_equal(b.received(net, ["d"]), spikes))
