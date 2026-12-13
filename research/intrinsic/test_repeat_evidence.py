import unittest

import numpy as np

from . import repeat_evidence as r


class RepeatEvidenceTest(unittest.TestCase):
    def test_exact_repetition_with_stale_trace_and_other_ports(self):
        state = r.Repeat()
        a = list(range(1,10))
        self.assertIsNone(state.step(a, 0))
        self.assertFalse(state.on.any())
        self.assertFalse(state.w.any())
        self.assertEqual(np.flatnonzero(state.previous[0]).tolist(), a)
        for _ in range(3):
            state.step([15], 1)
            state.step([], 0)
            state.step([14], None)
            state.step([13], 0, learn=False)
        self.assertEqual(np.flatnonzero(state.previous[0]).tolist(), a)
        self.assertEqual(state.w[1,15], 2)
        self.assertIs(state.step(a[::-1], 0), False)
        self.assertEqual(np.flatnonzero(state.on[0]).tolist(), a)
        self.assertTrue(np.all(state.w[0,a] == 1))

    def test_exact_conducting_mask_is_also_evidence(self):
        state = r.Repeat()
        a = list(range(8))
        state.w[0,a] = 1
        state.on[0,a] = True
        state.w[0,30] = 1  # Silent, not in the conducting mask.
        self.assertIsNone(state.step(a+[31], 0))
        self.assertIsNone(state.step(a[:-1], 0))
        self.assertIs(state.step(a, 0), False)
        self.assertEqual(state.w[0,30], 0)
        self.assertTrue(np.all(state.w[0,a] == 2))
        self.assertEqual(np.flatnonzero(state.previous[0]).tolist(), a)

    def test_trace_is_frozen_even_for_an_exact_repeat(self):
        state = r.Repeat()
        state.step([513],0)
        for active, copy, learn in (([513],0,False), ([1],0,False), ([],0,True), ([513],None,True)):
            self.assertIsNone(state.step(active,copy,learn))
        self.assertFalse(state.on.any())
        self.assertFalse(state.w.any())
        self.assertEqual(np.flatnonzero(state.previous[0]).tolist(), [513])
        self.assertIs(state.step([513],0), False)

    def test_fresh_branches_one_or_two_spoofs_and_correction(self):
        state = r.Repeat()
        genuine = list(range(1,80))
        weak = [1 << i for i in range(9)]
        state.step(genuine,0)
        state.step(genuine,0)
        before = (state.w.copy(),state.on.copy(),state.previous.copy())
        single = r.intervention(state,0,genuine,weak,1)
        double = r.intervention(state,0,genuine,weak,2)
        self.assertTrue(single["after"]["correct"])
        self.assertFalse(double["after"]["correct"])
        self.assertTrue(double["pixel"]["correct"])
        self.assertEqual([p["correct"] for p in double["repair"]], [False,False,True])
        for expected, observed in zip(before,(state.w,state.on,state.previous),strict=True):
            np.testing.assert_array_equal(expected, observed)

    def test_synthetic_cost_reversal_and_alternation(self):
        result = r.synthetic()["courses"]
        weak = result["AAAAA"]
        self.assertEqual([p["a"]["correct"] for p in weak["repeat"]], [False,True,True,True,True])
        self.assertTrue(weak["h211"][0]["a"]["correct"])
        self.assertFalse(any(p["a"]["correct"] for p in weak["above_nine"]))
        self.assertFalse(any(p["updated"] for p in result["ABABABABAB"]["repeat"]))
        long = result["AAAAABBBBBAAAAA"]["repeat"]
        self.assertTrue(long[4]["a"]["correct"])
        self.assertTrue(long[9]["b"]["correct"])
        self.assertTrue(long[-1]["a"]["correct"])

    def test_common_denominator_excludes_unacquired_letters(self):
        def case(i, eligible):
            before = {name:dict(correct=name != "repeat" or eligible) for name in r.CONDITIONS}
            probe = dict(after=dict(correct=False), repair=[dict(correct=True)])
            runs = {str(n):dict.fromkeys(r.CONDITIONS,probe) for n in (1,2)}
            return dict(i=i,before=before,cases=[dict(runs=runs)]*3)
        result = r.summary([case(9,True),case(10,False)])
        self.assertEqual(result["individual"]["1"]["h211"]["eligible"], 2)
        self.assertEqual(result["individual"]["1"]["repeat"]["eligible"], 1)
        self.assertEqual(result["common"]["2"]["h211"]["lost_events"], 1)
        self.assertEqual(result["common"]["2"]["repeat"]["lost_classes"], 3)


if __name__ == "__main__":
    unittest.main()
