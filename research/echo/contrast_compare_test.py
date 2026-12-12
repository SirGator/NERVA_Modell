"""E11. Ensure transfer scores retain item-level reversals and detect identical controls."""
import unittest
from . import contrast_compare as compare
from . import contrast


def responses(**changes):
    return compare.assess(dict({c:contrast.expected(c) for c in contrast.DISPLAYS},**changes))


def case(before,after):
    return dict(baseline=before,arms={"A":dict(tests={"0":after})})


class ContrastCompare(unittest.TestCase):
    def test_denominators(self):
        score = compare.counts(responses())
        self.assertEqual([score[k] for k in ("identity","trained","practice","new","fresh","silent")],
                         [2,3,8,28,28,2])
        self.assertEqual([score[k] for k in ("fresh_single","fresh_double","fresh_mixed")],[12,4,12])
        self.assertEqual([score[k] for k in ("practice_single","practice_double","practice_mixed")],[4,2,2])
        self.assertEqual(compare.counts(responses(cc=None,cf="a",n="d"))["fresh"],25)
        with self.assertRaises(ValueError):
            responses(cc="invalid")
        with self.assertRaises(ValueError):
            responses(extra="a")

    def test_equal_totals_can_hide_a_change(self):
        cases = [case(responses(c="d"),responses(cs="a")),case(responses(cc=None),responses()),
                 case(responses(),responses(ff="a",nn="a"))]
        self.assertEqual(compare.pair(cases,"B","0"),
                         dict(wins=1,ties=1,losses=1,gained=2,lost=3,both=79,neither=0,switches=5))
        silent = [case(responses(c="d"),responses(c=None))]
        changes = compare.pair(silent,"B","0")
        self.assertEqual((changes["switches"],changes["neither"],changes["lost"]),(1,1,0))

    def test_practice_hits_are_separate(self):
        rows = [dict(sent="a" if j==0 else contrast.target(c),
                     example=contrast.target(c) if 0<j<6 else None)
                for c in contrast.TRAIN for j in range(7)]
        self.assertEqual(compare.application(rows),
                         dict(first=4,last=8,corrected=4,lost=0,demo_hits=40,examples=40,examples_a=20))
        self.assertEqual(compare.application([]),{})

    def test_exclude_duplicate_teaching_plans(self):
        def sample(diff):
            plans = {a:dict(lesson={},tests={t:responses() for t in compare.TIMES},mask=[False]*8)
                     for a in compare.ARMS}
            if diff:
                plans["A"]["mask"][0] = True
                plans["P"]["mask"][2] = True
            return dict(baseline=responses(),arms=plans)
        summary = compare.summary([sample(False),sample(True)])["groups"]["P"]
        self.assertEqual(summary["different_plans"],1)
        self.assertEqual(summary["different_only"]["0"]["both"],28)
        self.assertEqual(compare.summary([sample(False)])["groups"]["P"]["different_only"]["0"]["ties"],0)
