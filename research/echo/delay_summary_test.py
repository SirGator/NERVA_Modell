"""E9d. Count measured answers in physical key coordinates."""
from unittest import TestCase

from .delay_summary import evidence, response


class DelaySummaryTest(TestCase):
    def test_numeric_margin_uses_physical_keys(self):
        outcome = dict(sent="a",net=dict(drive=[1.,3.]))
        self.assertEqual(response(outcome,"da"),dict(sent="a",margin=-2.))
        self.assertEqual(response(dict(outcome,sent="d"),"ad"),dict(sent="d",margin=2.))

    def test_repeated_history_is_identified_across_branches(self):
        def answer(a,d):
            return dict(sent="a" if a>d else "d",net=dict(drive=[a,d]))
        p,q = answer(1.,2.),answer(2.,1.)
        item = dict(source="one-state",previous="d",expected="a",outcomes=dict(blank=q,p=p,q=q))
        first = evidence(dict(item,arm="P",i=81,shown="q"),"ad")
        second = evidence(dict(item,arm="Q",i=161,shown="p"),"ad")
        self.assertEqual(first,second)
        self.assertNotEqual(first,evidence(dict(item,source="different-state"),"ad"))
