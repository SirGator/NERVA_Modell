import unittest

from .recovery import MissRecovery


class RecoveryTests(unittest.TestCase):
    def feed(self, recovery, action, visible=False):
        executed = recovery.choose(action)
        recovery.observe(executed, visible)
        return executed

    def test_trial_needs_no_previous_success_and_stays_locked_after_failure(self):
        recovery = MissRecovery()
        self.assertEqual([self.feed(recovery, "a") for _ in range(5)], ["a"] * 4 + ["b"])
        self.assertEqual([self.feed(recovery, "a") for _ in range(10)], ["a"] * 10)
        self.feed(recovery, "a", visible=True)
        self.assertEqual([self.feed(recovery, "a") for _ in range(5)], ["a"] * 4 + ["b"])

    def test_wait_and_switch_interrupt_consecutive_misses(self):
        recovery = MissRecovery()
        for interrupt in ("wait", "b"):
            for _ in range(4):
                self.assertEqual(self.feed(recovery, "a"), "a")
            self.assertEqual(self.feed(recovery, interrupt), interrupt)
        self.assertEqual(self.feed(recovery, "a"), "a")

    def test_successful_trial_rearms_without_carrying_failures(self):
        recovery = MissRecovery()
        for _ in range(4):
            self.assertEqual(self.feed(recovery, "b"), "b")
        self.assertEqual(self.feed(recovery, "b", visible=True), "a")
        self.assertEqual(recovery.misses, 0)
        self.assertFalse(recovery.spent)
        self.assertEqual(self.feed(recovery, "b"), "b")
