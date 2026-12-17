"""Public journal checks. These tests do not boot or change any guest."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import lab, study
from .guest_layout import Layout


class LayoutAudit(TestCase):
    def setUp(self):
        self.data = runner.load(study.ARCHIVE)

    def test_guest_only_and_no_paste_route(self):
        with self.assertRaises(RuntimeError):
            Layout()
        src = lab.guest_source()
        self.assertNotIn("self.toys.letter(", src)
        self.assertIn("self.toys.press(chr(event.keyval))", src)

    def test_reject_substituted_physical_key(self):
        row = self.data["phases"][1]["rows"][0]
        self.assertEqual(row["event"], {"hid": "a", "key": "b", "hardware": 38})
        for column, value in (("hardware", 56), ("hid", "b"), ("key", "a")):
            with self.subTest(field=column):
                prior = deepcopy(row["event"])
                row["event"][column] = value
                with self.assertRaises(ValueError):
                    study.check(self.data)
                row["event"] = prior
        row["reports"] = [["b"], []]
        with self.assertRaises(ValueError):
            study.check(self.data)

    def test_reject_unchanged_pixels_and_missing_restoration(self):
        self.assertEqual(study.check(self.data), {"a": 6, "b": 6, "wait": 3})
        bad = deepcopy(self.data)
        bad["phases"][1]["rows"][0]["after"] = bad["start"]
        with self.assertRaises(ValueError):
            study.check(bad)
        self.data["phases"][2]["layout"] = self.data["phases"][1]["layout"]
        with self.assertRaises(ValueError):
            study.check(self.data)
