import unittest
from .required_fields import Required, REST


class RequiredTests(unittest.TestCase):
    def test_incomplete(self):
        r=Required()
        r.observe({1,2},[0,0])
        self.assertEqual(r.evaluate({1,2})["new"],[])
        r.observe({1,2},[0])
        self.assertEqual(r.evaluate({1})["old"],["a"])
        self.assertEqual(r.evaluate({1})["new"],[])
        self.assertEqual(r.evaluate({1,2,3})["new"],["a"])
        self.assertEqual(r.evaluate({3})["new"],[])

    def test_late_update_and_competition(self):
        r=Required()
        for _ in range(2):
            r.observe({1,2},[0,REST])
        r.observe({1},[0])
        self.assertEqual(r.count[0],2)
        self.assertEqual(r.evaluate({1})["new"],["a"])
        self.assertEqual(r.evaluate({1,2})["new"],["a","quiet"])
        for _ in range(2):
            r.observe({1,3},[])
        self.assertEqual(r.evaluate({1,2,3})["new"],[])

    def test_spurious_common_evidence(self):
        r=Required()
        for _ in range(2):
            r.observe({1,2,3},[1])
            r.observe({1,2,4},[1])
        self.assertEqual(r.shared[1],{1,2})
        self.assertEqual(r.evaluate({1,5})["missing"],{"d":1})
        r.observe({1,5},[1])
        self.assertEqual(r.evaluate({1,5})["new"],["d"])
