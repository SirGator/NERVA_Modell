"""Intervention checks for the temporal quiet path in H232."""
from copy import deepcopy
import unittest

from .successor_rest import contrast
from .test_successor_control import window


class RestTest(unittest.TestCase):
    def test_overlap_preserves_original_drive(self):
        for args in (dict(quiet=True), dict(held=True)):
            a = window(spatial=True, **args)
            b = deepcopy(a)
            b["bins"][1]["us"] += 1
            contrast(a, b, True)
            b["bins"][1]["motor"][0] += 1
            with self.assertRaisesRegex(ValueError, "before current"):
                contrast(a, b, True)

    def test_current_changes_but_excitation_remains(self):
        a = window(quiet=True, effect=True)
        b = deepcopy(a)
        b["quiet"]["connected"] = False
        for tick in b["bins"]:
            tick["inhibition"] = 0
        b["keys"] = ["a"]
        contrast(a, b, True)
        b["bins"][4]["relay"][0] += 1
        with self.assertRaisesRegex(ValueError, "drive differs"):
            contrast(a, b, True)

    def test_cannot_drop_spatial_quiet(self):
        with self.assertRaisesRegex(ValueError, "quiet switch"):
            contrast(window(spatial=True), window(spatial=True, wired=False) |
                     {"quiet": dict(fired=[True, False], connected=False)}, True)

    def test_unchanged_drive_needs_identical_predictions(self):
        with self.assertRaisesRegex(ValueError, "upstream"):
            contrast(window(), window(effect=True), True)
