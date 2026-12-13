import unittest
from string import ascii_lowercase

import numpy as np

from . import provisional_contact as p


class ProvisionalContactTest(unittest.TestCase):
    def test_pre_update_gate_and_release(self):
        model = p.Provisional(1)
        self.assertIs(model.step([2], 0), False)
        self.assertTrue(model.on[0,2])
        # A newly confirmed contact cannot block another feature on this step.
        self.assertIs(model.step([2,4], 0), False)
        self.assertEqual(model.on[0,[2,4]].tolist(), [True,True])
        # The preceding confirmation still counts even when absent now.
        self.assertIs(model.step([7], 0), True)
        self.assertEqual(model.w[0,[2,4,7]].tolist(), [1,0,1])
        self.assertEqual(model.on[0,[2,4,7]].tolist(), [True,False,False])
        self.assertIs(model.step([8], 0), False)
        self.assertTrue(model.on[0,8])

    def test_no_copy_or_another_port_cannot_change_a_silent_contact(self):
        model = p.Provisional(2)
        for fields in ([1], [1], [2]):
            model.step(fields, 0)
        self.assertEqual(model.w[0,2], 1)
        self.assertFalse(model.on[0,2])
        weights, mask = model.w[0].copy(), model.on[0].copy()
        for _ in range(5):
            self.assertIsNone(model.step([2], None))
            model.step([2], 1)
        np.testing.assert_array_equal(model.w[0], weights)
        np.testing.assert_array_equal(model.on[0], mask)
        self.assertEqual(model.w[1,2], 4)
        self.assertIs(model.step([3], 0), False)
        self.assertTrue(model.on[0,3])

    def test_one_extra_field_blocks_c_with_identical_c_input_and_weight(self):
        plain, shared = p.one_feature(False), p.one_feature(True)
        self.assertTrue(plain["c_on"])
        self.assertFalse(shared["c_on"])
        for left, right in zip(plain["steps"], shared["steps"], strict=True):
            self.assertEqual(left["weights"][:3], right["weights"][:3])
        for result, gate in ((plain, False), (shared, True)):
            last = result["steps"][-1]
            self.assertEqual(last["active"], [2])
            self.assertEqual(last["weights"][2], 1)
            self.assertIs(last["gate"], gate)

    def test_alternation_with_and_without_one_shared_feature(self):
        a = list(range(64))
        disjoint, overlap = list(range(64,128)), list(range(63,127))
        for b in (disjoint, overlap):
            result = p.pair(a, b)
            self.assertEqual(result["A"][0], 64)
            self.assertEqual(result["AAB"], result["A"])
            self.assertEqual(result["AABB"], result["A"][::-1])
            self.assertEqual(result["AABABA"], result["A"])
        self.assertEqual(p.pair(a, disjoint)["ABAB"], [64-16*128,64])
        self.assertEqual(p.pair(a, overlap)["ABAB"], [64-16*63]*2)

    def test_disjoint_and_shared_strata_keep_ordered_pairs(self):
        examples = {key:list(range(16*i,16*i+16)) for i,key in enumerate(ascii_lowercase)}
        examples["b"][0] = 0
        reference = p.h.positive.series(examples, 0)["records"]
        previous = p.h.paired(examples, reference)
        result = p.paired(examples, reference, previous)
        self.assertEqual(result["single"]["provisional"]["hits"], 26)
        self.assertEqual(result["abab"]["disjoint"]["pairs"], 648)
        self.assertEqual(result["abab"]["overlap"]["pairs"], 2)
        self.assertEqual(result["abab"]["disjoint"]["provisional"]["only_b"], 648)
        self.assertEqual(result["abab"]["overlap"]["provisional"]["neither"], 2)
        self.assertEqual(result["totals"]["AAB"]["provisional"]["only_a"], 650)
        self.assertEqual(result["totals"]["AABB"]["provisional"]["only_b"], 650)
        self.assertNotIn("provisional", previous["single"])


if __name__ == "__main__":
    unittest.main()
