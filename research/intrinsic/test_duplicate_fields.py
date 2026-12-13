import unittest
from collections import Counter

import numpy as np

from . import duplicate_fields as d


class DuplicateFields(unittest.TestCase):
    def test_distance(self):
        a = Counter({1:2,2:4,3:1,4:2})
        b = Counter({1:1,2:2,3:1,5:4})
        self.assertEqual(d.distance(a,b),
                         dict(lost=1,gained=1,exact=4,exact_l1=9,capped=3,capped_l1=5))
        self.assertEqual(d.distance(Counter("xy"),Counter("yx"))["exact"],0)
        above = d.distance(Counter("xxxxxxyy"),Counter("xxxxyyyy"))
        self.assertEqual((above["lost"],above["gained"],above["capped"],above["exact"]),(0,0,0,2))

    def test_threshold_and_border(self):
        gray = np.full((180,180),72,dtype=np.int16)
        gray[91,[31,45,60]] = 71
        gray[79,16] = gray[135,16] = 0
        first,second = d.words(gray)
        self.assertEqual((first,second),((31,91,46,92),(60,91,61,92)))
        whole = d.spatial.fields(gray)
        tile = d.crop(whole,second)
        self.assertTrue(np.array_equal(tile,d.spatial.fields(gray[84:99,53:68])))
        self.assertEqual(d.histogram(tile),Counter(1<<n for n in range(64)))
        with self.assertRaises(ValueError):
            d.crop(whole,(6,91,8,92))
        with self.assertRaises(ValueError):
            d.words(np.full_like(gray,72))

    def test_direction_requires_every_pair(self):
        cases = [(Counter("aabcc"),Counter("abbcc")), (Counter("aabb"),Counter("ab"))]
        self.assertEqual(list(d.consistent(cases)),[1,0])
        self.assertEqual(list(d.consistent([(y,x) for x,y in cases])),[0,1])

    def test_repeated_word(self):
        # Two identical glyphs and one narrower replacement on a long empty line.
        def image(narrow):
            gray = np.full((170,180),100,dtype=np.int16)
            for x in (20,70,120):
                gray[88:97,x:x+(2 if x==20 and narrow else 4)]=0
            grid = d.spatial.fields(gray)
            return grid,d.histogram(grid),d.words(gray)
        a,b = image(False),image(True)
        left,right = [d.residual(full,*(d.histogram(d.crop(grid,box)) for box in boxes[:2]))
                      for grid,full,boxes in (a,b)]
        self.assertNotEqual(left.pop(0),right.pop(0))
        self.assertEqual(left,right)
        self.assertEqual(d.distance(a[1],b[1])["lost"],0)
        self.assertGreater(d.distance(a[1],b[1])["exact"],0)
        with self.assertRaises(ValueError):
            d.residual(Counter({3:1}),Counter({3:2}))

    def test_no_terminal_swap(self):
        gray = np.full((800,1280),100,dtype=np.int16)
        different = gray.copy()
        different[290,300] = 0
        with self.assertRaises(ValueError):
            d.compare(dict(gray=gray),dict(gray=different))
