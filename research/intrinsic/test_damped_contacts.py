import unittest

import numpy as np

from . import damped_contacts as d
from .own_effect import local


class DampedContactsTest(unittest.TestCase):
    def test_selective_before_firing_even_when_not_learning(self):
        model = d.DampedContacts()
        fields = list(range(8))
        model.w[:2, fields] = 1
        before = model.w.copy()
        self.assertEqual(model.advance(fields, None, False)[:2], [8, 8])
        self.assertEqual(model.advance(fields, 0, False)[:2], [-120, 8])
        np.testing.assert_array_equal(model.w, before)

    def test_copied_zero_and_saturation_do_not_change_plasticity(self):
        actual = d.DampedContacts()
        reference = d.RecordedContacts()
        for i in range(20):
            fields = list(range(i%4, 12))
            copied = 0 if i%3 else 1
            expected = local(reference.w > 0, fields, copied)
            reference.advance(fields, copied)
            self.assertEqual(actual.advance(fields, copied), expected["drive"])
            np.testing.assert_array_equal(actual.w, reference.w)
        self.assertEqual(actual.copies, reference.copies)
        self.assertEqual(actual.w.max(), 4)

    def test_same_copy_suppression_on_both_image_paths(self):
        blank = np.zeros((7, 7), np.int16)
        shown = blank.copy()
        shown[3, 3] = 100
        for path, alternate in ((shown, blank), (blank, shown)):
            original, other = d.DampedPathway(), d.DampedPathway()
            for model in (original, other):
                model.sample(blank, [])
                fields = model.sample(shown, ["a"])["active"]
                model.sample(blank, [])
            for model, raster in ((original, path), (other, alternate)):
                response = model.sample(raster, ["a"])
                self.assertEqual(response["fired"], [])
                self.assertEqual(model.spikes[0], 0)
                self.assertEqual(model.model.copies, ["a", "a"])
                self.assertEqual(model.snapshot({"a":fields})["hits"], int(raster is shown))
                self.assertEqual(model.events[-1]["weights"], d.base.digest(model.model.w))

    def test_physical_copy_does_not_veto_other_port(self):
        model = d.DampedPathway()
        blank = np.zeros((5, 5), np.int16)
        glyph = blank.copy()
        glyph[2, 2] = 100
        model.sample(blank, [])
        model.sample(glyph, ["d"])
        model.sample(blank, [])
        result = model.sample(glyph, ["a"])
        self.assertEqual(result["fired"], [1])
        self.assertEqual(model.spikes[1], 1)


if __name__ == "__main__":
    unittest.main()
