from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_alignment as alignment
from . import intrinsic_revival_probe as probe
from .line_history import read


class AlignmentTests(TestCase):
    def test_reference_is_not_a_control_and_ties_count_both_ways(self):
        comparison = alignment.comparison([7, 3, 7, 2])
        self.assertEqual(comparison["median"], 3)
        self.assertEqual(comparison["at_least_actual"], 1)
        self.assertEqual(comparison["at_most_actual"], 3)

    def test_original_and_shifted_totals_have_independent_checks(self):
        data = read(alignment.RESULT)
        with redirect_stdout(StringIO()):
            alignment.verify(data)
            row = data["trials"][0]
            with patch.dict(row, max_error=0.1), self.assertRaisesRegex(ValueError, "residual"):
                alignment.verify(data)
            row["shifts"][5][1] += 0.01
            with self.assertRaisesRegex(ValueError, "unexplained"):
                alignment.verify(data)
            row["shifts"][0][0] += 0.01
            with self.assertRaisesRegex(ValueError, "unshifted"):
                alignment.verify(data)

    def test_means_are_bound_to_the_same_synapses(self):
        data = read(alignment.RESULT)
        data["trials"][0]["displaced"].reverse()
        with self.assertRaisesRegex(ValueError, "displacements"):
            alignment.verify(data)

    def test_shifted_probe_repeats_the_original_untouched(self):
        data = read(probe.TIMING_RESULT)
        with redirect_stdout(StringIO()):
            probe.verify(data, timing=True)
            with (
                patch.dict(data, alignment="changed"),
                self.assertRaisesRegex(ValueError, "timing"),
            ):
                probe.verify(data, timing=True)
