"""Hand-computed tables, label permutation and selection controls."""

from itertools import product
from unittest import TestCase

import numpy as np

from .line_information import classify, information, paired_gain, rank, stats
from .line_inputs import select


class InformationTests(TestCase):
    def test_exact_and_inverted_both_carry_one_bit(self):
        for pair, correct in [((1, 0), 16), ((0, 1), 0)]:
            s = stats([pair] * 8)
            self.assertEqual((s["bits"], s["correct"], s["entropy"]), (1, correct, 1))
            self.assertEqual(s["swap_tail"], 2 / 2**8)
        self.assertEqual(stats([(1, 1)] * 8)["bits"], 0)
        self.assertEqual(stats([(1, 0), (0, 1)] * 4)["bits"], 0)

    def test_lean_example_and_null(self):
        pairs = [(1, 0)] * 5 + [(0, 1), (1, 1), (0, 0)]
        s = stats(pairs)
        self.assertAlmostEqual(s["bits"], 0.18872188)
        self.assertAlmostEqual(s["lower"], 0.18033688)
        perm = [
            information([p[::-1] if v else p for p, v in zip(pairs, mask, strict=True)])
            for mask in product((False, True), repeat=8)
        ]
        self.assertAlmostEqual(sum(perm) / len(perm), s["null_bits"])
        self.assertAlmostEqual(sum(x >= s["bits"] - 1e-7 for x in perm) / len(perm), s["swap_tail"])
        for bad in ([], [(1, 2)], [(1, 1.1)]):
            with self.assertRaises(ValueError):
                stats(bad)

    def test_nearest_mean_and_rank_have_distinct_questions(self):
        train = np.array([[[4, 1], [1, 1]], [[2, 1], [1, 3]]])
        x = np.array([[[8, 1], [7, 1]], [[2, 1], [1, 2]], [[1, 1], [1, 1]]])
        self.assertEqual(classify(train, x), [[1, 1], [1, 0], [0, 0]])
        self.assertEqual(rank(train, x), {"correct": 2, "ties": 1})
        self.assertEqual(classify(train[:, ::-1], x)[:2], [[0, 0], [0, 1]])
        with self.assertRaises(ValueError):
            classify(train, x[:, :, :1])

    def test_exact_swap_on_paired_predictions(self):
        ref = [(1, 0), (0, 0), (1, 0)]
        alt = [(0, 1), (0, 1), (1, 0)]
        self.assertEqual(
            paired_gain(ref, alt), {"better": 0, "worse": 2, "delta": -3, "swap_tail": 0.5}
        )
        self.assertEqual(paired_gain(alt, alt)["swap_tail"], 1)

    def test_sample_is_balanced_and_disjoint(self):
        rows = [(i * 100 + j, 12 * (-1) ** j, str(i * 100 + j)) for i in range(13) for j in (0, 1)]
        seen = set()
        found = select([(2001, 11, "x"), *rows], seen)
        self.assertEqual(len(seen), 24)
        self.assertEqual(sum(x[1] < 0 for x in found), 12)
        self.assertNotIn("x", seen)
        with self.assertRaises(ValueError):
            select(rows, seen)


class ContinuousMeasurements(TestCase):
    def test_only_completed_blocks_after_boundaries(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from .open_followup import sealed

        with TemporaryDirectory() as work:
            folder = Path(work)
            for i in [3, 4, 6]:
                (folder / f"segment-{i:04d}-summary.json").touch()
            self.assertEqual(list(sealed(folder, None, start=4)), [folder / "segment-0004"])

    def test_reject_reset_or_changed_configuration(self):
        from .line_extend import validate

        previous = {
            "native": {"offset": 200},
            "config": {"seed": 3},
            "binary": "b",
            "iso": "d",
            "display_awake": "x",
        }
        row = dict(
            previous,
            native={"offset": 500},
            observations=300,
            parent_hash="a",
            framework_revision="f",
        )
        panel = {"framework": "f"}
        validate(row, previous, "a", panel)
        for edit in (
            {"parent_hash": "x"},
            {"config": {"seed": 4}},
            {"new_environment": True},
            {"observations": 299},
        ):
            with self.assertRaises(ValueError):
                validate(row | edit, previous, "a", panel)
