"""E12. Keep independent and assisted choices separate and preserve multi-column comparisons."""
from copy import deepcopy
import unittest

from . import contrast_compare, weave, weave_compare as compare
from .weave_audit_test import record


def scored(override):
    replies = {cue:weave.expected(cue) for cue in weave.DISPLAYS}
    replies.update(override)
    return contrast_compare.assess(replies,compare.GROUPS)


class WeaveCompare(unittest.TestCase):
    def test_middle_blank_in_a_double(self):
        item = compare.count(scored({"c c":None,"c f":"a"," c ":"d"}))
        self.assertEqual((item["new_single"],item["new_double"],item["new_mixed"]),(11,3,11))
        self.assertEqual(item["new"],25)
        self.assertEqual(item["fresh"],28)
        self.assertEqual((item["new_a"],item["new_d"]),(12,15))
        with self.assertRaises(ValueError):
            scored({"hh":"d"})

    def test_blocks_and_rounds_count_each_independent_visit_once(self):
        for arm in "AIJH":
            rows,_ = record(arm,["a"]*56)
            score = compare.application(rows)
            self.assertEqual((score["first"],score["last"],score["corrected"],score["lost"]),(4,4,0,0))
            self.assertEqual((score["examples"],score["examples_a"],score["demo_hits"]),(20,0,0))
            self.assertEqual((score["a"],score["d"],score["silent"]),(56,0,0))

    def test_equal_totals_and_loss_direction(self):
        def arm(values):
            return dict(tests={t:scored(values) for t in compare.scores.TIMES})
        sample = dict(arms=dict(I=arm({"c c":"a"}),A=arm({"c f":"a"}),J=arm({}),H=arm({"c f":"a"})))
        pair = compare.compare_pair([sample],"IA")["0"]["new"]
        self.assertEqual((pair["ties"],pair["gained"],pair["lost"],pair["switches"]),(1,1,1,2))
        other = compare.compare_pair([sample],"HJ")["64"]["new"]
        self.assertEqual((other["losses"],other["gained"],other["lost"]),(1,0,1))

    def test_report_changed_order_only_for_equal_material(self):
        rows,_ = record("J",["a"]*56)
        other = deepcopy(rows)
        self.assertEqual(compare.changes(rows,other),[])
        other[8],other[9] = other[9],other[8]
        self.assertEqual(compare.changes(rows,other),[9,10])
        other[9]["example"] = None
        with self.assertRaises(ValueError):
            compare.changes(rows,other)
