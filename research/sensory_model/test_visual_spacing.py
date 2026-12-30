"""Cross-check compact summaries using the two complete native archives."""

from copy import deepcopy
from unittest import TestCase

from . import visual_frame as frame
from . import visual_guest as guest
from . import visual_spacing as study


class CompactReports(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = guest.read(study.ARCHIVE)
        cls.first = next(frame.read(frame.ARCHIVE))["model"]["learning"]

    def test_summary_separates_missing_signals_carry_and_rounding(self):
        report = study.evaluate(self.data)
        self.assertEqual(len(self.data["frames"]), 194)
        windows = report["new_windows"]
        self.assertEqual(windows["auto"]["rounded_only"], 92)
        self.assertEqual(windows["carry"]["weight_changed"], 91)
        self.assertEqual(windows["carry"]["carry_changed"], 1)
        for group in windows.values():
            self.assertEqual(group["no_signal"], 4)
            self.assertEqual(sum(group.values()), 96)
        checked = report["new_spacing"]
        self.assertEqual(sum(v["checked_requests"] for v in checked.values()), 34_154_622)
        for v in checked.values():
            self.assertGreater(v["max_ratio"], 0)
            self.assertLess(v["max_ratio"], 1)
            self.assertEqual(v["below_half_gap"], v["checked_requests"])
        self.assertEqual(report["guest"]["auto"]["requests"], 55_330_410)
        self.assertEqual(report["guest"]["carry"]["weight_changes"], 51_824)
        self.assertEqual(report["guest"]["quiet"]["requests"], 0)
        self.assertEqual(report["guest"]["pair"]["integrations"], 0)

    def test_bad_counts_inconsistent_bounds_and_misclassified_rounding_are_rejected(self):
        first = self.data["frames"][0]["summary"]
        for field in (
            "max_request",
            "weight_changes",
            "requests",
            "integrations",
            "signal_integrations",
            "requests_without_change",
        ):
            altered = deepcopy(first)
            altered[field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.check(altered, [self.first], "auto")
        for field in ("checked_requests", "max_ratio", "below_half_gap"):
            altered = deepcopy(first)
            altered["direct_spacing"][field] += 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "spacing"):
                study.check(altered, [self.first], "auto")
        altered = deepcopy(first)
        altered["windows"].update(rounded_only=0, no_signal=1)
        with self.assertRaisesRegex(ValueError, "window"):
            study.check(altered, [self.first], "auto")
        with self.assertRaisesRegex(ValueError, "spacing"):
            study.check(
                first | {"windows": dict.fromkeys(study.WINDOWS, 0) | {"other": 1}},
                [self.first],
                "carry",
            )

    def test_reject_swapped_or_incomplete_sessions(self):
        bad = deepcopy(self.data)
        del bad["guest"]["quiet"]
        with self.assertRaisesRegex(ValueError, "guest"):
            study.evaluate(bad)
        swapped = deepcopy(self.data)
        swapped["frames"][:2] = reversed(swapped["frames"][:2])
        with self.assertRaisesRegex(ValueError, "order"):
            study.evaluate(swapped)
