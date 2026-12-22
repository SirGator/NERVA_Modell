import unittest

from .receptor_context import audit_permutation


class ReceptorContextTests(unittest.TestCase):
    def test_pulse_audit_checks_the_intervention_and_shared_tail(self):
        baseline = dict(input_pulses=[[1, 0], [3, 6], [4, 12]])
        adapted = dict(input_pulses=[[1, 0], [9, 6]])
        matched = dict(input_pulses=[[1, 0], [9, 12]])
        self.assertEqual(audit_permutation([baseline, baseline], [adapted, baseline],
                                           [matched, baseline], 1), 1)
        with self.assertRaisesRegex(ValueError, "timing"):
            audit_permutation([baseline], [adapted], [dict(input_pulses=[[1, 0], [10, 12]])], 1)
        with self.assertRaisesRegex(ValueError, "suffix"):
            audit_permutation([baseline, baseline], [adapted, adapted], [matched, matched], 1)
        with self.assertRaisesRegex(ValueError, "untouched"):
            audit_permutation([baseline], [adapted], [dict(input_pulses=[[1, 6], [9, 12]])], 1)
