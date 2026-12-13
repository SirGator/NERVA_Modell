"""Controls for the H228 geometric and inhibitory decompositions."""
import unittest

import numpy as np

from . import shifted_effect as check


def grid(*values):
    return np.asarray([values],dtype=np.uint64)


def memory(known, positive=(0,)):
    """One predictive port; the two quiet rows are present but unconfirmed."""
    rows = [set() for _ in range(len(check.old.PORTS)+2)]
    rows[check.old.PORTS.index("s")] = {(0,i) for i in positive}
    return {(0,i) for i in known},rows


class ShiftedEffectTest(unittest.TestCase):
    def test_translation_of_support_does_not_imply_equal_values(self):
        a,b,c,d = [np.zeros((41,4),np.uint64) for _ in range(4)]
        a[38:40,2]=[1,2]
        b[38:40,2]=[3,4]
        c[:2,2]=[5,6]
        d[:2,2]=[7,8]
        self.assertEqual(check.displacement(a,b,c,d),
                         dict(y=38,x=0,left=2,right=2,aligned=True,before=False,after=False))
        c[:2,2]=[1,2]
        self.assertTrue(check.displacement(a,b,c,d)["before"])
        d[:2,2]=[3,4]
        self.assertTrue(check.displacement(a,b,c,d)["after"])
        b[40,0]=1
        self.assertFalse(check.displacement(a,b,c,d)["aligned"])
        self.assertIsNone(check.displacement(a,a,c,d))
        self.assertIsNone(check.displacement(a,b,c,c))

    def test_raw_return_counts_as_retained_projected_value(self):
        trace = check.test.Persistent(grid(1,2,0))
        changed = grid(3,2,0)
        trace.advance(changed,True,True)
        trace.trace.quiet = True
        trace.advance(changed,False,False)
        trace.advance(changed,False,False)
        before = grid(3,4,0)
        start,_ = trace.advance(before,True,False)
        after = grid(1,4,0)
        actual,_ = trace.advance(after,True,True)
        self.assertNotEqual(before[0,0],after[0,0])
        self.assertTrue(np.array_equal(start,actual))
        out = check.assess(memory(range(5)),start,actual,grid(2,4,0))
        effect, = out["effects"]
        self.assertEqual((effect["retained_only"],effect["added_only"]),(1,0))

    def test_mixed_and_moved_codes_count_once(self):
        # 1 is retained, 2 occurs in both groups, 3 moved to a new field.
        # 8 is unfamiliar, so it contributes no inhibition.
        row=check.assess(memory(range(6)),grid(0,1,2,4,3,5,8),
                         grid(0,1,2,2,0,3,8),grid(0,0,0,0,0,5,0))
        self.assertEqual((row["extra"],row["missing"],row["retained"],row["added"],row["both"]),
                         (4,1,3,2,1))
        detail, = row["effects"]
        self.assertEqual(detail,dict(port="s",excitation=1,common=0,extra=3,missing=1,
                                     retained_only=1,added_only=1,mixed=1))

    def test_either_of_two_groups_alone_blocks_the_response(self):
        mem=memory(range(19))
        reset=grid(*([0]*19))
        start=grid(*range(10),*([0]*9))
        actual=grid(*range(19))
        out=check.assess(mem,start,actual,reset)
        effect, = out["effects"]
        self.assertEqual((effect["retained_only"],effect["added_only"],effect["mixed"]),(9,9,0))
        self.assertEqual(out["read"]["intersection"]["keys"],["s"])
        for alone in (start,grid(*([0]*10),*range(10,19))):
            self.assertEqual(check.assess(mem,start,alone,reset)["read"]["field"]["keys"],[])
        at_limit=grid(*range(9))
        self.assertEqual(check.assess(mem,at_limit,at_limit,at_limit)["read"]["field"]["keys"],["s"])

    def test_union_failure_alone_does_not_prove_excess_inhibition(self):
        mem=memory(range(10))
        actual=grid(*range(1,9))
        out=check.assess(mem,actual,actual,grid(0,9,9,9,9,9,9,9))
        self.assertEqual(out["effects"][0]["excitation"],0)
        self.assertEqual(out["effects"][0]["extra"],8)
        self.assertEqual([out["read"][key]["keys"] for key in ("field","reset","intersection","union")],
                         [[],["s"],[],[]])
        self.assertEqual(check.old.discharge(mem,check.spatial.pool(actual)|{(0,0)})["keys"],["s"])


if __name__=="__main__":
    unittest.main()
