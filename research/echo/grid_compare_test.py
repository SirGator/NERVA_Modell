"""E13. Verify positions, paired switches and the two opportunities to revise an error."""
import unittest

from . import contrast_compare, grid, grid_compare as check
from .grid_audit_test import record


def scored(override):
    replies = {cue:grid.expected(cue) for cue in grid.DISPLAYS}
    replies.update(override)
    return contrast_compare.assess(replies,check.GROUPS)


class GridComparison(unittest.TestCase):
    def test_positions_and_complete_content(self):
        item = check.count(scored({"b k":"a","bk ":None,"  v":"d"}))
        self.assertEqual((item["fresh"],item["fresh_single"],item["fresh_pair"]),(21,11,10))
        self.assertEqual((item["fresh_complete"],item["fresh_partial"]),(6,2))
        self.assertEqual((item["fresh_spaced"],item["fresh_first_two"],item["fresh_last_two"]),(3,3,4))
        self.assertEqual((item["fresh_middle"],item["fresh_right"],item["fresh_left"]),(4,3,4))
        self.assertEqual((item["practice_complete"],item["new"]),(4,28))

    def test_errors_by_unaided_visit(self):
        answers = []
        for cue in grid.TRAIN:
            k = grid.target(cue)
            answers.extend([None,k,k,k,None] if k=="a" else [None,None,None,None,k])
        summary = check.learning("M",record("M",answers))
        self.assertEqual((summary["first"],summary["middle"],summary["last"]),(0,6,6))
        self.assertEqual((summary["corrected_early"],summary["held"],summary["corrected_late"]),(6,0,6))
        self.assertEqual((summary["corrected"],summary["lost"]),(6,0))
        self.assertEqual((summary["retried_errors"],summary["correct_next"],summary["lost_next"]),(18,12,6))
        self.assertEqual((summary["markers"],summary["p"],summary["q"]),(24,6,18))
        self.assertEqual((summary["examples"],summary["followed"]),(18,6))

    def test_pairing_not_only_accuracy(self):
        def branch(cue,k):
            return dict(tests={t:scored({cue:"a"}) for t in check.TIMES},choices=[k]*60,examples=[None]*60)
        c = dict(arms=dict(M=branch("b k","d"),N=branch(" bk","a")))
        pair = check.compare_pair([c],"MN")
        self.assertEqual(pair["changed_answers"],60)
        self.assertEqual(pair["changed_examples"],0)
        for t in check.TIMES:
            r = pair[t]["fresh"]
            self.assertEqual((r["ties"],r["gained"],r["lost"],r["switches"]),(1,1,1,2))
