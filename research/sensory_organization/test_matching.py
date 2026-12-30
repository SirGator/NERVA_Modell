from unittest import TestCase

from .matched import designs, materialize
from .matching import calibration, fast, match
from .pathways import paths


class MatchedContactSelection(TestCase):
    def setUp(self):
        self.rows = [
            [120 * (i // 120) + (i + j + 1) % 120 for j in range(6)] for i in range(240, 480)
        ]

    def test_equal_frequency_polarity_and_target(self):
        rates = [1 + i % 3 for i in range(240)]
        for t in ("interleaved", "inverted"):
            masks = match(12, t, self.rows, rates)
            self.assertEqual(len({n for row in masks for n in row}), 2 * len(masks))
            self.assertEqual(masks, match(12, t, self.rows, rates))
            for a, b in masks:
                self.assertEqual(a // 12, b // 12)
                row = self.rows[a // 12 - 240]
                x, y = row[a % 12], row[b % 12]
                self.assertEqual(rates[x - 240], rates[y - 240])
                self.assertEqual((x % 5 == 4), (y % 5 == 4))
                self.assertTrue(fast(x, t))
                self.assertFalse(fast(y, t))
                self.assertFalse(fast(a // 12, t))
        with self.assertRaises(ValueError):
            match(12, "inverted", self.rows, [0] * 240)

    def test_probe_panel_has_training_images_only_and_no_teaching(self):
        x = calibration(12, "interleaved")
        self.assertEqual(x["lessons"], [])
        self.assertEqual(x["at"], [0])
        self.assertEqual(len(x["probes"]), 13)
        self.assertTrue(all(set(q) == {"cue"} for q in x["probes"]))
        variants = designs()
        self.assertEqual(len(variants), 32)
        template = {"inverted": {"pairs": [[3000, 3001], [3002, 3003]]}}
        a, b = [
            materialize(template, variants[f"inverted-fixed-0-{source}-1"])
            for source in ("early", "late")
        ]
        self.assertFalse(a["layout"]["learning"][3][3])
        self.assertTrue(a["layout"]["learning"][1][1])
        self.assertNotEqual(a["intervention"].pop("contacts"), b["intervention"].pop("contacts"))
        self.assertEqual(a, b)

    def test_exact_direction_reversal_includes_every_contact(self):
        x, y = [
            paths({"local": self.rows, "pairs": match(12, t, self.rows, [1] * 240)}, t)
            for t in ("interleaved", "inverted")
        ]
        self.assertEqual(len(x["all"]), 1440)
        self.assertEqual(x["el"], y["le"])
        self.assertEqual(x["le"], y["el"])
        self.assertEqual(x["ee"], y["ll"])
        self.assertFalse(set(x["el"]) & set(y["el"]))
