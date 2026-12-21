"""Check that each retained input has an independent recovery budget."""

import unittest

from .indexed import IndexedRecovery


class IndexedRecoveryTests(unittest.TestCase):
    def test_return_preserves_only_that_inputs_credit_and_misses(self):
        controller = IndexedRecovery()
        first = controller.for_tonic([[6, 9]])
        first.observe("b", True)
        for _ in range(4):
            first.observe("b", False)
        second = controller.for_tonic([[6, 10]])
        self.assertEqual(second.choose("b"), "b")
        second.observe("a", True)
        self.assertIs(controller.for_tonic([[6, 9]]), first)
        self.assertEqual(first.choose("b"), "a")
        self.assertEqual(second.effective, "a")
        self.assertEqual(second.misses, 0)

    def test_overflow_evicts_the_least_recently_used_context(self):
        controller = IndexedRecovery()
        first = controller.for_tonic([[1, 1]])
        second = controller.for_tonic([[1, 2]])
        self.assertIs(controller.for_tonic([[1, 1]]), first)
        controller.for_tonic([[1, 3]])
        self.assertIs(controller.for_tonic([[1, 1]]), first)
        self.assertIsNot(controller.for_tonic([[1, 2]]), second)
        self.assertEqual(len(controller.entries), 2)

    def test_zero_capacity_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be positive"):
            IndexedRecovery(0)
