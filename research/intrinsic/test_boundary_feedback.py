import unittest

import numpy as np

from . import boundary_feedback as b


class BoundaryFeedbackTest(unittest.TestCase):
    def test_move_copy_once_and_do_not_learn_refresh(self):
        blank = np.zeros((8, 8), dtype=np.int16)
        glyph = blank.copy()
        glyph[3, 3] = 90
        reset = blank+100
        actual, corrected = b.RecordedContacts(), b.RecordedContacts()
        actual_events = b.advance(actual, blank, reset, 0)
        fixed_events = b.advance(corrected, blank, reset, 0, glyph)
        self.assertNotEqual(actual_events, fixed_events)
        self.assertEqual(fixed_events, b.patterns(blank, glyph))
        self.assertEqual(np.flatnonzero(corrected.w[0]).tolist(), fixed_events)
        self.assertEqual(actual.copies, ["a"])
        self.assertEqual(corrected.copies, actual.copies)
        self.assertEqual(corrected.w.max(), 1)

    def test_first_copy_and_empty_pair(self):
        model = b.RecordedContacts()
        image = np.zeros((5, 5), dtype=np.int16)
        b.advance(model, None, image, 0)
        b.advance(model, image, image+100, None, image)
        self.assertEqual(model.copies, ["a"])
        self.assertFalse(model.w.any())

    def test_stricter_readout_can_help_or_harm(self):
        model = b.Contacts()
        fields = {"a":list(range(8)), "d":list(range(8, 16))}
        model.w[0, :8] = 1
        model.w[1, 8:16] = 2
        model.w[1, 30] = 1
        old = model.w.copy()
        first = b.test_contacts(model.w, fields, 1)
        second = b.test_contacts(model.w, fields, 2)
        self.assertEqual(b.compare(first, second), dict(gained=["d"], lost=["a"], retained=[]))
        np.testing.assert_array_equal(model.w, old)
        with self.assertRaises(ValueError):
            b.test_contacts(model.w, fields, 0)

    def test_only_unique_matching_firing_counts(self):
        model = b.Contacts()
        model.w[:2, :8] = 1
        result = b.test_contacts(model.w, {"a":list(range(8))}, 1)
        self.assertEqual(result["hits"], 0)
        self.assertEqual(result["other"], {"a":["a", "d"]})


if __name__ == "__main__":
    unittest.main()
