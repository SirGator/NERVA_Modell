import unittest
from unittest.mock import patch

import numpy as np

from . import audit


class ExposureTest(unittest.TestCase):
    def test_only_single_side_transitions(self):
        def fake(key):
            frame = np.array([[[value]*3 for value in key]])
            return key, frame, np.array(key, dtype=np.float64)
        states = [(a, b) for a in range(2) for b in range(2)]
        with patch.object(audit, "decode", side_effect=fake):
            mapping, summary = audit.exposure({i: s for i, s in enumerate(states)})
        self.assertEqual(len(mapping), 4)
        self.assertEqual(summary["changed_pixels"], [1])
        self.assertEqual(summary["gray_cells"], [1])
        self.assertEqual(summary["gray_change"], [1.0])

    def test_unrelated_pixel_change_rejected(self):
        with patch.object(audit, "decode", return_value=((1, 0), None, None)):
            with self.assertRaisesRegex(ValueError, "additional changes"):
                audit.exposure({0: "image", 1: "other"})
