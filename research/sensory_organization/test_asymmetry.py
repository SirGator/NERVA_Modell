from unittest import TestCase

from .asymmetry import FIELDS, SEEDS, designs, estimates, layouts
from .audit_confirmation import size_panel


class UnequalParts(TestCase):
    def test_equal_resources_in_both_roles(self):
        self.assertEqual(len(designs()), 66)
        self.assertEqual(
            size_panel(), {(*name.rsplit("-", 1), s) for name in designs() for s in SEEDS}
        )
        top = layouts()
        self.assertEqual(len(top), 33)
        for size in (120, 240, 360):
            for source in ("left", "right"):
                model = top[f"n{size}-from_{source}"]
                a, b = model.pop("learning")
                self.assertEqual(a[1], source == "left")
                self.assertTrue(a[0] and b[1] and b[0] != a[1])
                self.assertEqual(model, top[f"n{size}-1"])

    def test_mirror_orientation_and_order_are_not_independent_samples(self):
        example = {k: {s: dict.fromkeys(FIELDS, 0.0) for s in SEEDS} for k in layouts()}
        for s in SEEDS:
            example["n120-1"][s]["kept"] = 1
            example["n120-from_left"][s]["kept"] = 1
            example["n360-from_right"][s]["kept"] = 1
        report = estimates(example)
        self.assertEqual(report["primary"]["direction"]["mean"], 1.0)
        self.assertEqual(report["primary"]["size"]["mean"], 0.5)
        self.assertEqual(report["primary"]["size"]["coverage"], 0.975)
        self.assertEqual(report["primary"]["size"]["n"], 32)
