"""Small rational boundary cases shared with CheckEchoRetention.lean."""
from fractions import Fraction as Q
from unittest import TestCase

from .retention import bounds


class RetentionTests(TestCase):
    active = {0, 1}
    prior = [{0: Q(1, 4), 1: Q(3, 4)}, {}]

    def compare(self, gain, compensation=Q(1, 4), epsilon=0):
        fresh = [{0: compensation, 1: Q(1, 4)}, {1: gain, 2: Q(1, 2)}]
        after = [compensation + Q(1, 4), gain]
        return bounds(self.active, self.prior, fresh, [1, 0], after, 0, epsilon)

    def test_strict_at_the_boundary(self):
        self.assertEqual(self.compare(Q(1, 2)), (0, 0))
        self.assertEqual(self.compare(Q(3, 4)), (-Q(1, 4), -Q(1, 4)))

    def test_compensating_change_preserves_an_uncertified_response(self):
        self.assertEqual(self.compare(Q(3, 4), Q(3, 4)), (-Q(1, 4), Q(1, 4)))

    def test_two_ports_share_the_error_budget(self):
        self.assertEqual(self.compare(Q(1, 4), epsilon=Q(1, 8)), (0, Q(1, 4)))
        self.assertEqual(self.compare(Q(1, 4)), (Q(1, 4), Q(1, 4)))

    def test_inconsistent_measured_lead_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "bound violated"):
            bounds(self.active, self.prior, self.prior, [1, 0], [0, 1], 0, 0)
