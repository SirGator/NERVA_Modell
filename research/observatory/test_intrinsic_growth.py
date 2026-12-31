"""Growth decisions must agree with the available source pool and the original clock."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from . import intrinsic_growth as growth


class TestIntrinsicGrowth(unittest.TestCase):
    def setUp(self):
        self.data = growth.read(growth.RESULT)
        self.final = self.data["samples"][-1]["arms"]

    def test_published_decisions(self):
        growth.verify(self.data)
        self.assertEqual(self.final["intact"]["totals"]["formed"], 14)
        for name in ("G", "H"):
            self.assertEqual(self.final[name]["totals"]["above_gate"], 0)
            self.assertEqual(self.final[name]["high"]["formed"], 255)

    def test_pruning_is_not_required_for_return(self):
        for name in ("G", "H"):
            visual = self.final[name]["visual_test"]
            interrupted = visual["interrupted"]
            self.assertEqual(interrupted["inventory"][1], [0, 390])
            self.assertEqual(interrupted["pre"]["stored_above_gate"], interrupted["pre"]["removed"])
            self.assertEqual(interrupted["first_search"], 102)
            self.assertEqual(interrupted["first_formation"], 200)
            for pair in ("interrupted", "unpruned"):
                self.assertEqual(visual[pair]["post"]["formed"], 256)

    def test_early_pruning_rejected(self):
        self.final["G"]["visual_test"]["interrupted"]["pre"]["min_below_us"] = 299999
        with self.assertRaisesRegex(ValueError, "unsupported pruning"):
            growth.verify(self.data)

    def test_unqualified_formation_rejected(self):
        self.final["G"]["totals"]["formed"] += 1
        with self.assertRaisesRegex(ValueError, "demand"):
            growth.verify(self.data)

    def test_candidate_substitution_rejected(self):
        self.final["H"]["high"]["candidates"] += 1
        with self.assertRaisesRegex(ValueError, "preconditions"):
            growth.verify(self.data)

    def test_hour_is_not_a_recorded_continuation(self):
        self.data["samples"][-1]["input_offset"] = growth.HOUR
        with self.assertRaisesRegex(ValueError, "clock"):
            growth.verify(self.data)

    def test_only_pixels_change_in_first_ten_seconds(self):
        with TemporaryDirectory() as tmp:
            image = Path(tmp) / "in.ppm"
            Image.new("RGB", (4, 3), "white").save(image)
            row = {"frame": str(image), "feedback": ["up"], "blocked_motion": "up"}
            control = growth.dark_control([row] * 300, Path(tmp))
            self.assertEqual(control[200:], [row] * 100)
            for record in control[:200]:
                self.assertEqual(record | {"frame": str(image)}, row)
                self.assertNotEqual(record["frame"], row["frame"])
            with Image.open(control[0]["frame"]) as dark:
                self.assertEqual(dark.size, (4, 3))
                self.assertIsNone(dark.getbbox())


if __name__ == "__main__":
    unittest.main()
