"""Tests for the read-only, sealed desktop comparison."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import intrinsic_guests as audit


class GuestComparison(unittest.TestCase):
    def test_published_timing_and_contact_accounting(self):
        data = audit.read(audit.OUTPUT)
        audit.verify(data)
        self.assertEqual(data["first_events"]["H3"]["i"], 19)
        self.assertEqual(data["differences"]["core_total"]["first"], 81)
        self.assertEqual(data["differences"]["sent"]["different"], 6430)
        data["paired"]["state"]["synapses_last"] += 1
        with self.assertRaisesRegex(ValueError, "inconsistent summary"):
            audit.verify(data)

    def test_exact_timing_survives_equal_counts_and_bins(self):
        groups = {259: 2}
        empty = [0, 0, None, 0, [0] * 10]
        active = [2, 1, 200, 0, [2] + [0] * 9]
        row = {"i": 0, "start": 1, "end": 50000, "spikes": 2, "regions": [empty, empty, active]}
        folder = Path("unused")
        with patch.object(
            audit, "read", return_value={"omitted": 0, "events": [[200, 259], [300, 259]]}
        ):
            a = audit.raster(folder, row, groups)
        with patch.object(
            audit, "read", return_value={"omitted": 0, "events": [[200, 259], [301, 259]]}
        ):
            b = audit.raster(folder, row, groups)
        self.assertEqual(list(a - b), [(300, 259)])
        self.assertEqual(list(b - a), [(301, 259)])

    def test_omissions_are_rejected(self):
        with (
            patch.object(audit, "read", return_value={"omitted": 1, "events": []}),
            self.assertRaisesRegex(ValueError, "incomplete event"),
        ):
            audit.raster(Path("unused"), {"i": 0, "spikes": 0}, {})

    def test_changed_five_ms_bin_is_rejected(self):
        row = {
            "i": 0,
            "start": 1,
            "end": 50000,
            "spikes": 1,
            "regions": [[1, 1, 5001, 0, [1] + [0] * 9]],
        }
        with (
            patch.object(audit, "read", return_value={"omitted": 0, "events": [[5001, 259]]}),
            self.assertRaisesRegex(ValueError, "regional summary"),
        ):
            audit.raster(Path("unused"), row, {259: 0})

    def test_missing_publication_stops_before_reading_journals(self):
        with TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "missing publication"):
            audit.measure(Path(tmp))

    def test_zero_based_indices_and_equal_lengths(self):
        self.assertEqual(audit.difference([2], [3], int), {"first": 0, "different": 1})
        self.assertEqual(audit.difference([3], [3], int), {"first": None, "different": 0})
        with self.assertRaises(ValueError):
            audit.difference([1], [], int)


if __name__ == "__main__":
    unittest.main()
