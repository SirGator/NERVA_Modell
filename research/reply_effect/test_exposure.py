"""TYPE first-image interventions with and without a natural output split."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import exposure as e
from .test_glyph import A, D, SILENT


def original(choices):
    return SimpleNamespace(path=Path("."), rows=[None]*len(choices), config={"plastic": False},
                           points=[("initial.nvm", (12,))], choices=choices)


class Interventions(unittest.TestCase):
    def run_case(self, left, right, actual, length):
        def replay(path, rows, state, camera, *, config, pending, replacements):
            self.assertEqual((state, pending), ("initial.nvm", (12,)))
            self.assertEqual(config, {"plastic": False})
            self.assertEqual(replacements, {i: i for i in range(length)})
            return actual, (), False, False

        with patch.object(e.replay, "sequence", side_effect=replay):
            return e.run(original(left), original(right), len(left), list(range(8)), length, "camera")

    def test_equal_recordings_can_diverge_after_a_temporary_input(self):
        same = [A, D, SILENT, A]
        result = self.run_case(same, same, [A, D, D], 2)
        self.assertEqual(result["first_choice"], 3)
        self.assertIsNone(result["matches_other"])
        self.assertIsNone(self.run_case(same, same, same, 4)["first_choice"])

    def test_a_partner_can_be_reproduced_or_neither_original_matched(self):
        left, right = [A, D, A], [A, D, SILENT]
        self.assertTrue(self.run_case(left, right, right, 2)["matches_other"])
        self.assertFalse(self.run_case(left, right, [A, D, D], 2)["matches_other"])
        self.assertFalse(self.run_case(left, right, left, 1)["matches_other"])
        with self.assertRaisesRegex(ValueError, "exceeds"):
            self.run_case(left, right, left, 4)

    def test_partner_pulse_timing_checked_even_when_choices_agree(self):
        left, right = [A, D], [dict(A, first_us=[0, 3]), SILENT]
        with self.assertRaisesRegex(ValueError, "prefix"):
            self.run_case(left, right, left, 1)
        self.assertTrue(self.run_case(left, right, right, 2)["matches_other"])


def reports():
    def test(k):
        return dict(source=k, exposures=[dict(exposed=n, first_choice=None, matches_other=False)
                                         for n in (1, 2, 4)])
    return [dict(points=p, arm=k, first_images=[str(p), str(p)+"d"], checked_through=6, split=6,
                 calibration="same", tests=dict(a9=test(k), d9=test(k)), glyph_only=True)
            for p in (10, 28) for k in "FKZ"]


class CompleteSeries(unittest.TestCase):
    def test_preserve_size_state_and_exposure(self):
        result = e.summarize(reports())
        self.assertEqual(len(result), 18)
        self.assertEqual((result[-1]["points"], result[-1]["arm"], result[-1]["exposed"]), (28, "Z", 4))

    def test_missing_duplicate_mismatched_images_and_sources(self):
        for what in ("duplicate", "missing", "image", "parent", "duration", "calibration"):
            cases = reports()
            if what == "duplicate":
                cases[0] = cases[1]
            elif what == "missing":
                cases.pop()
            elif what == "image":
                cases[0]["first_images"][0] = "different"
            elif what == "parent":
                cases[-1]["tests"]["d9"]["source"] = "different"
            elif what == "calibration":
                cases[-1]["calibration"] = "other"
            else:
                cases[2]["tests"]["a9"]["exposures"].pop()
            with self.subTest(what=what), self.assertRaises(ValueError):
                e.summarize(cases)
