import unittest

from .debian_motor_error import ARMS, delivery, design


class DebianMotorErrorTests(unittest.TestCase):
    def test_all_arms_use_both_questions_for_each_list(self):
        for index in (0, 1):
            cases = design(index)
            self.assertEqual(len(set(cases)), 10)
            for arm in ARMS:
                self.assertEqual({q for kind, _, q in cases if kind == arm}, {0, 1})

    def test_only_the_scheduled_motor_event_is_adapted(self):
        self.assertEqual(delivery("omit-command", 2, ["s"], "y"), ([], ["s"], True))
        self.assertEqual(delivery("omit-command", 2, ["y"], "y"), (["y"], ["y"], False))
        self.assertEqual(delivery("omit-command", 9, ["s"], "y"), (["s"], ["s"], False))
        self.assertEqual(delivery("omit-copy", 10, ["y"], "y"), (["y"], ["y"], False))

    def test_delivery_and_copy_are_independent(self):
        self.assertEqual(delivery("intact", 9, ["y"], "y"), (["y"], ["y"], False))
        self.assertEqual(delivery("omit-honest", 9, ["y"], "y"), ([], [], True))
        self.assertEqual(delivery("omit-copy", 9, ["y"], "y"), ([], ["y"], True))
        self.assertEqual(delivery("pass-no-copy", 9, ["y"], "y"), (["y"], [], True))
        self.assertEqual(delivery("substitute-copy", 9, ["y"], "y"), (["x"], ["y"], True))
        self.assertEqual(delivery("substitute-copy", 9, ["x"], "x"), (["y"], ["x"], True))
