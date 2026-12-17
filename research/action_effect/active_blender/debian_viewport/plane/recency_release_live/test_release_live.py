import unittest

from . import capture, verify


class ReleaseLiveTest(unittest.TestCase):
    def test_scoped_host_configuration(self):
        prior = capture.repeat.prior
        before = prior.INVENTORY
        with capture.protocol():
            intact = prior.initial("intact")
            self.assertEqual(intact | {"recency": "cut"}, prior.initial("cut"))
            self.assertTrue(intact["recency_release"])
            self.assertEqual(intact["outcome"], "intact")
            self.assertEqual(intact["seed"], 95821)
            self.assertEqual((prior.INVENTORY["cells"], prior.INVENTORY["contacts"]), (13107, 1221984))
        self.assertIs(prior.INVENTORY, before)

    def test_near_wait_uses_the_two_earliest_quorums(self):
        def result(key, quorums):
            return verify.near_wait({"key": key, "proposal": {"quorum_us": quorums}})

        self.assertEqual(result("wait", [30_000, 30_049, None, 37_000]), 1)
        self.assertEqual(result("wait", [30_050, 30_000, None, 37_000]), 0)
        self.assertEqual(result("wait", [None, None, 36_000, None]), 0)
        self.assertEqual(result("up", [30_000, 30_049, None, 37_000]), 0)
