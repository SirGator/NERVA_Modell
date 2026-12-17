import unittest

from .eligibility_diagnostic import choose, eligibility


class Readout(unittest.TestCase):
    def test_native_lead(self):
        self.assertEqual(choose([19_001, 19_050, None, None]), "wait")
        self.assertEqual(choose([19_001, 19_051, None, None]), 0)
        self.assertEqual(choose([None, 19_051, None, None]), 1)

    def test_eligibility_retains_observed_candidate_delay(self):
        logged = {
            "action": 0,
            "prepared_us": [15_001, 15_081, 15_161, 15_241],
            "quorum_us": [19_001, 19_081, 35_161, 19_241],
            "forecast": [[], [[15_651, 1]], [[15_731, 0]], [[19_241, 2]]],
        }
        eligible, retained, estimated = eligibility(logged)
        self.assertEqual(eligible, [False, True, True, False])
        self.assertEqual(retained, [None, 19_081, 35_161, None])
        self.assertEqual(estimated, [35_001, 19_081, 35_161, 35_241])
        self.assertEqual(choose(retained), 1)

    def test_fallback_is_distinct_from_observed_abstention(self):
        logged = {
            "action": 0,
            "prepared_us": [15_001, 15_081, 15_161, 15_241],
            "quorum_us": [19_001, 19_081, 19_161, 19_241],
            "forecast": [[], [], [], []],
        }
        _, retained, estimated = eligibility(logged)
        self.assertEqual(choose(retained), "wait")
        self.assertEqual(choose(estimated), 0)


if __name__ == "__main__":
    unittest.main()
