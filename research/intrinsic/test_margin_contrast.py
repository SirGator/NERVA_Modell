"""H266. Verify the signed difference and paired-offset restriction."""
from unittest import TestCase
from itertools import product
from . import margin_contrast as m


class Contrast(TestCase):
    def test_all_ordered_pairs(self):
        for a,b in product(range(2,17),repeat=2):
            l,r=m.contrast(a,b)
            self.assertEqual((r,l),m.contrast(b,a))
            self.assertEqual(min(l,r),2)
            self.assertEqual(l-r,a-b)
            self.assertTrue(l<=a and r<=b)
            self.assertEqual(r<=a and l<=b,b+2<=2*a and a+2<=2*b)
        with self.assertRaises(ValueError):
            m.contrast(1,16)

    def test_offsets_must_agree(self):
        hits=[dict(unit=3,offsets=[[10,20],[0]])]
        limits=[[[(2,16),(16,2)],[(16,16)]]]
        self.assertEqual(m.narrow(hits,limits,[(3,3),(2,2)]),[])
        self.assertEqual(m.narrow(hits,limits,[(16,2),(2,2)]),[dict(unit=3,offsets=[[20],[0]])])
        self.assertEqual(m.narrow(hits,limits,[(2,16),(2,2)]),[dict(unit=3,offsets=[[10],[0]])])
