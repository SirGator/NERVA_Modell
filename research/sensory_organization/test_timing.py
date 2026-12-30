from unittest import TestCase

from .confirm import SEEDS as EARLIER
from .timing import DELAY, FIELDS, SEEDS, contrast, designs, local, report
from .trials import build


class RegionalTiming(TestCase):
    def test_only_local_slots_and_only_two_regions(self):
        self.assertEqual(len(local()), 1440)
        self.assertTrue(all(240 <= i // 12 < 480 and i % 12 < 6 for i in local()))
        self.assertEqual(local(), sorted(set(local())))
        self.assertFalse(set(SEEDS) & set(EARLIER))
        arms = designs()
        self.assertEqual(len(arms), 10)
        for t in DELAY:
            a, b = [build(29001, 1, arms[f"{p}-{t}"]) for p in (0, 1)]
            a["intervention"]["practice"] = True
            self.assertEqual(a, b)
            self.assertEqual(b["intervention"]["contacts"], local())
            self.assertEqual(b["intervention"]["at"], b["at"][1:])

    def test_mirror_average_precedes_paired_difference(self):
        row = {k: {"both": x} for k, x in zip(DELAY, (0.5, 1, 0.25, 0.5, 0.75), strict=True)}
        x = contrast(row, "both")
        self.assertEqual((x["difference"], x["over_uniform"]), (0.375, 0))
        data = {
            s: {
                phase: {
                    k: dict.fromkeys(FIELDS, d["both"] if phase == "00" else 0.4)
                    for k, d in row.items()
                }
                for phase in ("00", "01", "10", "11")
            }
            for s in SEEDS
        }
        outcome = report(data)
        for d in outcome["primary"].values():
            self.assertEqual(d["n"], 40)
            self.assertAlmostEqual(d["mean"], 0.375)
            self.assertEqual(d["coverage"], 0.975)
        self.assertEqual(outcome["contrasts"]["both"]["acute"]["coverage"], 0.95)
        self.assertEqual(outcome["contrasts"]["accuracy"]["00"]["coverage"], 0.95)
        with self.assertRaises(ValueError):
            report({})
