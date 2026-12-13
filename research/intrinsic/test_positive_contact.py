import unittest

import numpy as np
from . import positive_contact as p


class PositiveTests(unittest.TestCase):
    def test_all_states_against_scalar_step(self):
        for w in range(5):
            for e in range(3):
                for copied in (0,1,None):
                    for active in (False,True):
                        s = p.Positive(2)
                        s.w[0,5],s.trace[0,5] = w,e
                        s.step([5] if active else [],copied)
                        hit = copied==0 and active
                        expected = min(4,w+1+int(e>0)) if hit else (max(0,w-1) if copied==0 else w)
                        self.assertEqual(s.w[0,5],expected)
                        self.assertEqual(s.trace[0,5],2 if hit else max(0,e-1))
                        self.assertEqual(s.eligible,int(hit and e>0))
                        self.assertEqual(s.effective,int(hit and e>0 and w<3))

    def test_no_positive_update_on_silence_or_other_key(self):
        s = p.Positive(2)
        s.step([2,4,6],0)
        s.step([2,4,8],1)
        self.assertEqual(s.eligible,0)
        s.step([2,4,8],0)
        self.assertEqual(s.eligible,2)
        self.assertEqual(s.w[0,[2,4,6,8]].tolist(),[3,3,0,1])
        before = s.w.copy()
        for _ in range(6):
            s.step([2,4,6],None)
        np.testing.assert_array_equal(before,s.w)
        self.assertFalse(s.trace.any())
        s.step([8],0)
        self.assertEqual(s.w[0,8],2)

    def test_positive_can_prevent_transfer(self):
        a,b = list(range(68)),list(range(64))
        series = p.reversal(a,b,0)
        self.assertEqual(series["base"][2][1],64)
        self.assertEqual(series["positive"][2][1],0)
        self.assertEqual(series["positive"][3],series["base"][3])
        self.assertEqual(p.reversal(a,b,1),series)
        expired = p.reversal(a,b,2)
        self.assertEqual(expired["base"],expired["positive"])

    def test_shared_fields_do_not_prevent_bounded_recovery(self):
        rng = np.random.default_rng(71)
        for _ in range(48):
            a,b = [np.flatnonzero(rng.random(200)<0.4).tolist() for i in range(2)]
            d = p.reversal(a,b,0)
            self.assertEqual(d["positive"][2],[len(a)-16*len(set(b)-set(a)),len(b)-16*len(set(a)-set(b))])
            self.assertEqual(d["base"][2],[len(a)-16*len(set(a)^set(b)),len(b)])
            self.assertEqual(d["positive"][3:],d["base"][3:])

    def test_only_unique_new_response_counts(self):
        a,b = list(range(85)),list(range(84))
        result = p.series({"a":a,"b":b},0)
        self.assertEqual(result["totals"]["positive"]["first"],{"None":2})
