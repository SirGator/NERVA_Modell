"""Small regressions for the structural intervention and two offline controls."""
import unittest

import numpy as np

from . import affine, affine_copy, affine_prompt


class AffineTests(unittest.TestCase):
    def test_candidate_archive_is_separate(self):
        templates = {p: (affine.ROOT/"examples"/p).read_text() for p in affine.BASE}
        files = templates.copy()
        affine.intervention(files)
        self.assertIn('b"NV103A01"', files["hundred/checkpoint.rs"])
        self.assertNotIn('NV100M01', files["hundred/checkpoint.rs"])
        self.assertEqual(templates["hundred/plastic.rs"], files["hundred/plastic.rs"])
        self.assertIn("incoming[target] = src;", files["hundred/reference.rs"])
        self.assertIn("N / 128", files["hundred/reference.rs"])
        self.assertNotIn("sources(i,", files["hundred/reference.rs"])

    def test_minimum_feedback_ticks(self):
        for graph, n, ticks in [("H100", 100_000, [44, 44]),
                                ("H103", 100_000, [4, 4]),
                                ("H103", 100_000_000, [15, 14])]:
            self.assertEqual([affine_copy.earliest(n, graph, "d", k) for k in "ad"], ticks)

    def test_only_instruction_ink_is_removed(self):
        a = np.full((800, 1280, 3), 255, dtype=np.uint8)
        a[88:92, 8:322] = 4
        a[92, 8:146] = 6
        b = a.copy()
        b[94, 323:380] = 0
        b[80, 8] = 90
        stripped = affine_prompt.strip(b, a, "same")
        self.assertEqual(np.count_nonzero(stripped != b), 3 * 1394)
        self.assertTrue(np.all(stripped[94, 323:380] == 0))
        self.assertEqual(stripped[80, 8, 0], 90)
        b[88, 8] = 0
        with self.assertRaises(ValueError):
            affine_prompt.strip(b, a, "same")


if __name__ == "__main__":
    unittest.main()
