"""E12. Small ledgers for delayed confirmations and repeated emissions."""
import math
from types import SimpleNamespace
import unittest

from . import weave_witness as witness
from .command_audit import update
from .field_audit import EXTRA

START = 10_000_001
NEXT = START+witness.WINDOW


def state(edges,pending=None):
    return SimpleNamespace(edges=edges,pending=pending or {})


def row(start,cue,sent,spikes,example=None):
    return dict(cue=cue,sent=sent,example=example,
                net=dict(start=start,spikes=[[start+t,s] for t,s in spikes]))


class WitnessTest(unittest.TestCase):
    def test_settlement_follows_old_action_not_current_action(self):
        old = state({(788,0):.5,(EXTRA,1):.5},
                    {(788,0):(START+300,True),(EXTRA,1):(START+310,False)})
        new = state({(788,0):update(.5,True),(EXTRA,1):update(.5,False)})
        rows = [row(START," g","d",[(300,788),(310,EXTRA)]),
                row(NEXT,"lg","a",[(300,788),(310,EXTRA)])]
        terms = witness.changes([(0,788),(10,EXTRA)],old,new,"da",rows,START,2)
        self.assertEqual([(t["key"],t["cue"],t["source"],t["wave"]) for t in terms],
                         [("d"," g",1,"cue"),("a"," g",1,"cue")])
        self.assertEqual([t["settled"] for t in terms],[NEXT+300,NEXT+310])
        totals = witness.contribution(terms)
        self.assertAlmostEqual(totals["d"],(update(.5,True)-.5)*math.exp(-310/300))
        self.assertAlmostEqual(totals["a"],(update(.5,False)-.5)*math.exp(-1))
        self.assertLess(totals["margin"],0.)
        records = witness.partition(dict(a=0,d=0),totals,terms)["by_origin"]
        self.assertEqual((len(records),records[0]["sensors"],records[0]["field"]),(1,1,1))
        rows[0]["sent"] = "a"
        with self.assertRaises(ValueError):
            witness.changes([(0,788)],old,new,"da",rows,START,2)

    def test_repeated_emission_separates_parent_and_current_cue(self):
        old = state({(7,0):.5},{(7,0):(START-7500,False)})
        w = update(.5,False)
        new = state({(7,0):update(w,True)})
        rows = [row(START,"ll","a",[(300,7),(8000,7)])]
        terms = witness.changes([(0,7)],old,new,"ad",rows,START,1)
        self.assertEqual([(x["wave"],x["source"],x["settled"]) for x in terms],
                         [("parent",0,START+300),("cue",1,START+8000)])
        self.assertLess(terms[0]["delta"],0.)
        self.assertGreater(terms[1]["delta"],0.)
        self.assertAlmostEqual(witness.contribution(terms)["a"],(update(w,True)-.5)*math.exp(-310/300))

    def test_missing_example_and_refractory_reuse_rejected(self):
        old = state({(2,0):.5},{(2,0):(START+600,True)})
        new = state({(2,0):update(.5,True)})
        rows = [row(START,"gl","a",[(600,2)]),row(NEXT,"gg","a",[(300,2)])]
        with self.assertRaises(ValueError):
            witness.changes([(0,2)],old,new,"ad",rows,START,2)
        rows[0]["example"] = "d"
        terms = witness.changes([(0,2)],old,new,"ad",rows,START,2)
        self.assertEqual(terms[0]["wave"],"example")
        rows[1]["net"]["spikes"].append([NEXT+600,2])
        with self.assertRaises(ValueError):
            witness.changes([(0,2)],old,new,"ad",rows,START,2)

    def test_unexplained_increment_and_bad_total_rejected(self):
        rows = [row(START,"lg","d",[(300,3)])]
        for old in (state({}),state({(3,0):.5})):
            with self.assertRaises(ValueError):
                witness.changes([(0,3)],old,state({(3,0):.75}),"da",rows,START,1)
        with self.assertRaises(ValueError):
            witness.account(dict(a=0,d=0),dict(a=.5,d=.5),[])

    def test_lost_answers_keep_spaces_and_physical_order(self):
        base = {c:dict(sent="a") for c in witness.SINGLES}
        base["  f"] = dict(sent="d")
        after = dict(base)
        after[" n "] = witness.physical(dict(drive=[4.,1.],sent="d"),"da")
        after["  n"] = dict(sent=None)
        self.assertEqual(after[" n "]["margin"],-3.)
        self.assertEqual(witness.losses(base,after),[" n ","  n"])


if __name__=="__main__":
    unittest.main()
