"""Audit clocks and continuation state without private recordings."""

from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from . import intrinsic_duration as duration
from . import intrinsic_guests as guests
from . import intrinsic_transfer as transfer
from .line_history import read


class ContinuationTests(TestCase):
    def test_followup_requires_neural_and_auxiliary_state(self):
        data = read(duration.RESULTS)
        duration.verify(data)
        for group in data:
            summary = group["summary"]
            with (
                patch.dict(summary, parent_summary="changed"),
                self.assertRaisesRegex(ValueError, "broken"),
            ):
                duration.verify(data)
            with (
                patch.dict(summary["initial"]["E"], stored_utility=[]),
                self.assertRaisesRegex(ValueError, "broken"),
            ):
                duration.verify(data)
        with (
            patch.dict(data[1]["probe"], repeat_panel=False),
            self.assertRaisesRegex(ValueError, "panel"),
        ):
            duration.verify(data)

    def test_published_hour_uses_only_the_paired_final_recording(self):
        data = read(duration.RESULTS)
        self.assertEqual(len(data), 5)
        totals = duration.summarize(data)
        self.assertEqual(totals["neural_seconds"], 3600)
        self.assertEqual(totals["arms"]["intact"]["inhibitory_births"], 382)
        self.assertEqual(totals["arms"]["A"]["motor_silent"], 42003)
        self.assertEqual(totals["arms"]["G"]["formed"], 0)
        audit = read(guests.OUTPUT)
        guests.verify(audit)
        final = data[-1]["recording"]
        self.assertEqual(final["journal"], audit["journal_sha256"][1])
        self.assertEqual(data[-1]["summary"]["from"], audit["original_offset"])
        self.assertEqual(
            final["expected"], "088b06a9bd3fc3ec8396ac0fcd3b5e7a474ca01f5ccd7861968335741e9bfddd"
        )
        with patch.dict(final, paired_fork=False), self.assertRaisesRegex(ValueError, "origin"):
            duration.verify(data)

    def test_fixed_readout_does_not_silently_refit(self):
        x = np.array([[[1, 0], [0, 1]]])
        y = x[:, ::-1]
        scores = transfer.decode((x, x), (y, y))
        self.assertEqual(scores["early"], [[1, 0]])
        self.assertEqual(scores["late"], scores["early"])
        self.assertEqual(scores["fixed"], [[0, 1]])

    def test_separate_guest_uses_the_entire_hour_history(self):
        data = read(transfer.GUEST_RESULTS)
        late = read(duration.RESULTS)[-1]["summary"]
        with redirect_stdout(StringIO()):
            transfer.summarize(data, late)
        with (
            patch.dict(data["panel"], test_journal=data["panel"]["journals"][-1]),
            self.assertRaisesRegex(ValueError, "guest"),
        ):
            transfer.summarize(data, late)
        data["panel"]["journals"][5] = "changed"
        with self.assertRaisesRegex(ValueError, "guest"):
            transfer.summarize(data, late)

    def test_phase_count_groups_original_and_swapped_images(self):
        test = [(20, 7), (1800, -6), (2100, 9), (6100, -11)]
        votes = [[1, 0], [1, 1], [0, 1], [0, 0]]
        self.assertEqual(transfer.phase_counts(test, votes), {0: (3, 4), 1: (0, 2), 3: (1, 2)})
        with self.assertRaises(ValueError):
            transfer.phase_counts(test, votes[:-1])

    def test_future_panel_matches_ten_and_thirty_minute_models(self):
        data = read(transfer.RESULTS)
        last = read(duration.RESULTS)[1]["summary"]
        with redirect_stdout(StringIO()):
            transfer.summarize(data, last)
        data["panel"]["images"][-1][1] = 0
        with self.assertRaisesRegex(ValueError, "invalid test images"):
            transfer.summarize(data, last)
