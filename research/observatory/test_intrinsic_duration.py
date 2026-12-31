"""Audit clocks and continuation state without private recordings."""

from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from . import intrinsic_duration as duration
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

    def test_fixed_readout_does_not_silently_refit(self):
        x = np.array([[[1, 0], [0, 1]]])
        y = x[:, ::-1]
        scores = transfer.decode((x, x), (y, y))
        self.assertEqual(scores["early"], [[1, 0]])
        self.assertEqual(scores["late"], scores["early"])
        self.assertEqual(scores["fixed"], [[0, 1]])

    def test_future_panel_matches_ten_and_thirty_minute_models(self):
        data = read(transfer.RESULTS)
        last = read(duration.RESULTS)[1]["summary"]
        with redirect_stdout(StringIO()):
            transfer.summarize(data, last)
        data["panel"]["images"][-1][1] = 0
        with self.assertRaisesRegex(ValueError, "invalid test images"):
            transfer.summarize(data, last)
