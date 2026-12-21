import unittest

from .recovery import Recovery


class RecoveryTests(unittest.TestCase):
    def test_requires_an_observed_effect_and_four_failures(self):
        controller = Recovery()
        for _ in range(6):
            self.assertEqual(controller.choose("a"), "a")
            controller.observe("a", False)
        controller.observe("a", True)
        for _ in range(4):
            self.assertEqual(controller.choose("a"), "a")
            controller.observe("a", False)
        self.assertEqual(controller.choose("a"), "b")

    def test_single_intervention_until_another_effect(self):
        controller = Recovery("b", 4)
        self.assertEqual(controller.choose("wait"), "wait")
        self.assertEqual(controller.choose("b"), "a")
        for _ in range(6):
            self.assertEqual(controller.choose("b"), "b")
            controller.observe("b", False)
        controller.observe("b", True)
        self.assertEqual(controller.misses, 0)
