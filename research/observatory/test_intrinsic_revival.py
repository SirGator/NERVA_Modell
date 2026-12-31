from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_revival as revival
from . import intrinsic_revival_probe as probe
from .line_history import read


class RecoveryTests(TestCase):
    def test_in_flight_amplitude_does_not_count_as_revival(self):
        same = revival.summarize([[45, 10, 1, 1, 0.0, 0.0]], [(45, 10, 1)])
        self.assertEqual(same["inherited"], 1)
        self.assertEqual(same["transmitting"], 0)
        with self.assertRaisesRegex(ValueError, "inherited"):
            revival.summarize([[45, 10, 1, 1, 0.0, 0.0]], [(45, 10, 0)])

    def test_pair_rule_can_restore_and_erase_within_a_window(self):
        rows = [[45, 10, 1, 0, 0.0, 0.0]]
        events = [(45, 10, 0)]
        with self.assertRaisesRegex(ValueError, "impossible"):
            revival.summarize(rows, events)
        same = revival.summarize(rows, events, within_window=True)
        self.assertEqual(same["transmit_without_positive_endpoint"], 1)

    def test_repeated_id_is_not_an_independent_contact(self):
        with self.assertRaisesRegex(ValueError, "different contacts"):
            revival.summarize([[11, 1, 0, 0, 0.0, 0.0]] * 2, [(11, 1, 0)] * 2)

    def test_evidence_validates_cohort_and_inputs(self):
        data = read(revival.RESULT)
        with redirect_stdout(StringIO()):
            revival.verify(data)
            trial = data["trials"][0]
            with (
                patch.dict(trial["summary"], source="other"),
                self.assertRaisesRegex(ValueError, "source"),
            ):
                revival.verify(data)
            arms = trial["summary"]["blocks"][0]["arms"]
            arms["E"]["structure"]["zero_cohort"][0][1] += 1
            with self.assertRaisesRegex(ValueError, "different contacts"):
                revival.verify(data)

    def test_sham_and_cell_changes_are_checked(self):
        data = read(probe.RESULT)
        with redirect_stdout(StringIO()):
            probe.verify(data)
            with (
                patch.dict(data["trials"][0]["C"], mute={}),
                self.assertRaisesRegex(ValueError, "sham"),
            ):
                probe.verify(data)
            data["trials"][0]["C"]["restore"]["abs_change"][0][0] += 1
            with self.assertRaisesRegex(ValueError, "impossible change"):
                probe.verify(data)
