"""Synthetic REST controls. No model or recorded input required."""
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from . import glyph as g


class Swap(unittest.TestCase):
    def test_two_crossovers_keep_distinct_carets_and_exchange_only_the_cell(self):
        left = np.zeros((800, 1280, 3), np.uint8)
        right = left.copy()
        right[86:104, 278:287] = 100
        right[86:104, 332] = 255
        a, b, d = g.cross(left, right)
        self.assertEqual((d["inside_roi"], d["outside_roi"]), (162, 18))
        self.assertEqual(d["outside_xyxy_exclusive"], [332, 86, 333, 104])
        self.assertEqual(np.count_nonzero(a), 162*3)
        self.assertEqual(np.count_nonzero(b), 18*3)
        np.testing.assert_array_equal(a+b, right)
        self.assertFalse(left.any())
        np.testing.assert_array_equal(g.cross(a, b)[0], left)

    def test_missing_glyph_and_wrong_dimensions_are_rejected(self):
        empty = np.zeros((800, 1280, 3), np.uint8)
        with self.assertRaisesRegex(ValueError, "coincide"):
            g.cross(empty, empty)
        with self.assertRaisesRegex(ValueError, "desktops"):
            g.cross(empty, empty[1:])


SILENT = dict(keys=[], counts=[0, 0], first_us=[None, None])
A = dict(keys=["a"], counts=[1, 1], first_us=[1, 2])
D = dict(keys=["d"], counts=[1, 1], first_us=[3, 2])
LEFT = [SILENT, A, A]
RIGHT = [SILENT, A, D]


class OriginalTrajectory(unittest.TestCase):
    def setUp(self):
        self.saved = dict(parent="prior", config={"plastic": False}, native={"sha256": "final"},
                          journal_sha256="rows")
        self.measured = [dict(sent=A["keys"], motor=A["counts"], first_us=A["first_us"])
                         for _ in range(24)]
        self.segments = []

    def reproduce(self, stop, final="final"):
        def replay(path, rows, point, frame, *, config, pending, save):
            self.assertFalse(config["plastic"])
            self.assertEqual(pending, (rows[0],))
            self.segments.append((point.name, save.name, rows[0], rows[-1]))
            return [A]*len(rows), (rows[-1]+1,), False, False

        with (patch.object(g.journal, "validated", side_effect=[self.saved, {"native": {"sha256": "parent"}}]),
              patch.object(g.journal, "native_input", return_value=Path("model.nvm")),
              patch.object(g.journal, "entries", return_value=range(24)),
              patch.object(g.journal, "fingerprint", return_value=final),
              patch.object(g.rest_audit, "audit", return_value={"decisions": self.measured}),
              patch.object(g.motor, "initial_pending", return_value=(0,)),
              patch.object(g.replay, "sequence", side_effect=replay)):
            return g.reproduce(Path("test"), Path("work"), stop)

    def test_keep_one_checkpoint_per_possible_fork_and_check_the_remaining_steps(self):
        original = self.reproduce(3)
        self.assertEqual(self.segments, [("model.nvm", "0.nvm", 0, 0), ("0.nvm", "1.nvm", 1, 1),
                                         ("1.nvm", "2.nvm", 2, 23)])
        self.assertEqual(original.points[-1], (Path("work/1.nvm"), (2,)))
        self.assertEqual(len(original.choices), 24)

    def test_last_window_and_final_hash_must_match_even_for_first_image_only(self):
        with self.assertRaisesRegex(ValueError, "live state"):
            self.reproduce(1, final="unexpected")
        self.measured[-1]["first_us"] = [5, 6]
        with self.assertRaisesRegex(ValueError, "event archive"):
            self.reproduce(1)


class Effects(unittest.TestCase):
    def test_separate_delayed_timing_change_and_immediate_silence(self):
        delayed = g.effect(LEFT, RIGHT, 0, 3, RIGHT)
        self.assertIsNone(delayed["first_counts"])
        self.assertEqual((delayed["first_time"], delayed["first_choice"]), (3, 3))
        immediate = g.effect(LEFT, RIGHT, 1, 3, [SILENT])
        self.assertEqual(immediate["end"], 2)
        self.assertFalse(immediate["matches_other"])
        same = g.effect(LEFT, RIGHT, 2, 3, [A])
        self.assertEqual(g.summarize([delayed, immediate, same]),
                         dict(tested=3, counts=1, timing=2, immediate=1, delayed=1, matches_other=1))

    def test_third_choice_at_split_is_distinct_from_partner(self):
        result = g.effect(LEFT, RIGHT, 2, 3, [SILENT])
        self.assertEqual(result["first_choice"], 3)
        self.assertFalse(result["matches_other"])

    def test_no_truncation_or_following_an_incompatible_copy(self):
        for actual in [[], [SILENT, A], [SILENT, D, A], LEFT+[SILENT]]:
            with self.assertRaises(ValueError):
                g.effect(LEFT, RIGHT, 0, 3, actual)
        for other in [LEFT, [A, A, D]]:
            with self.assertRaisesRegex(ValueError, "split"):
                g.effect(LEFT, other, 0, 3, LEFT)

    def test_direction_uses_unchanged_checkpoint_and_reverse_for_background(self):
        original = g.Original(Path("a"), {"plastic": False}, list(range(3)),
                              [(n, (n,)) for n in range(3)], LEFT, {})
        other = g.Original(Path("d"), original.config, original.rows, original.points, RIGHT, {})
        schedules = []

        def run(folder, rows, point, frame, *, config, pending, replacements):
            self.assertEqual((point, pending, rows), (min(replacements), (point,), list(range(point, 3))))
            self.assertFalse(config["plastic"])
            schedules.append(replacements)
            return LEFT[point:], (), False, False

        swaps, reverse = dict(enumerate("abc")), dict(enumerate("xyz"))
        with patch.object(g.replay, "sequence", side_effect=run):
            result = g.direction(original, other, swaps, reverse, [1], Path("work"))
            self.assertEqual(schedules, [swaps, {0: "a"}, {1: "b"}, {2: "c"}, {1: "y"}])
            self.assertEqual(result["summary"]["outside"]["tested"], 1)
            with self.assertRaisesRegex(ValueError, "partner"):
                g.direction(original, other, swaps, reverse, [], Path("work"))
