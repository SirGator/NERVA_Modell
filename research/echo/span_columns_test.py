"""E14. Test direct additions and the limits of exact-character readouts."""
from itertools import combinations
import unittest

from . import span_columns as analysis


def snapshot(seed=7811):
    rows,replies = [],{}
    for j,c in enumerate(analysis.audit.probes(seed)):
        d = c in analysis.audit.FRESH and c not in analysis.SINGLES
        port = int(d)^int(seed==7813)
        replies[c] = "d" if d else "a"
        start = (32+j)*analysis.WINDOW+1
        net = dict(drive=[1.,2.] if port else [2.,1.],choice=port,views=[[],[1],[]],active=[1],
                   start=start,end=start+analysis.WINDOW-1,neurons=65536+1156,**dict.fromkeys(analysis.FROZEN,0))
        rows.append(dict(cue=c,sent=replies[c],net=net))
    return rows,dict(replies=replies,fresh=36)


class ColumnsTest(unittest.TestCase):
    def test_both_deletions_keep_the_glyph_fixed(self):
        for kind in analysis.KINDS:
            edges = analysis.additions(kind)
            self.assertEqual(len({(r["single"],r["pair"]) for r in edges}),24)
            for r in edges:
                x,y = r["single"],r["pair"]
                self.assertEqual(sum(a!=b for a,b in zip(x,y,strict=True)),1)
                fixed = analysis.SLOTS.index(r["kept"])
                self.assertEqual(x[fixed],y[fixed])
                self.assertNotEqual(x[fixed]," ")
                self.assertEqual(x[analysis.SLOTS.index(r["added"])]," ")
                self.assertEqual(len(set(y)-{" "}),1 if kind=="equal" else 2)
        self.assertEqual({r["single"] for r in analysis.EDGES["equal"] if r["pair"]=="e e"},
                         {"e  ","  e"})
        self.assertEqual({r["single"] for r in analysis.EDGES["mixed"] if r["pair"]==" ei"},
                         {" e ","  i"})

    def test_exact_single_character_beats_occupancy_for_reproducing_some_rules(self):
        # Even two occupied views of one column need not produce the same key.
        replies = {c:"d" if c[1]=="i" else "a" for c in analysis.audit.FRESH}
        self.assertTrue(analysis.compatible(replies,replies,(1,)))
        self.assertFalse(analysis.compatible(replies,replies,(1,),occupancy=True))
        self.assertNotEqual(replies[" i "],replies[" m "])
        result = analysis.limits()
        self.assertEqual(result["one_column_tables"],729)
        for column in analysis.SLOTS:
            self.assertEqual(result["fixed"][column],
                             dict(points=32,increase=8,correct_switch=8,both_origins=0))

    def test_two_column_bound_by_exhaustive_independent_enumeration(self):
        # Each pair class has 13 projected strings in any two columns.
        # Silence cannot create an a-to-d edge. Enumerate all binary maps.
        for kind in analysis.KINDS:
            triples = []
            for pair in analysis.PAIRS[kind]:
                u,v = [s for s in analysis.SINGLES if sum(a!=b for a,b in zip(s,pair,strict=True))==1]
                triples.append((u,v,pair))
            for i,j in combinations(range(3),2):
                keys = sorted({s[i]+s[j] for t in triples for s in t})
                self.assertEqual(len(keys),13)
                masks = [[1<<keys.index(s[i]+s[j]) for s in t] for t in triples]
                max_switched,max_both = 0,0
                for d in range(1<<len(keys)):
                    switched = both = 0
                    for a,b,p in masks:
                        if d&p:
                            switched += int(not d&a)+int(not d&b)
                            both += int(not d&(a|b))
                    max_switched,max_both = max(max_switched,switched),max(max_both,both)
                bound = analysis.fixed_bound(analysis.EDGES[kind],(i,j))
                self.assertEqual((max_switched,max_both),(8,4))
                self.assertEqual((bound["correct_switch"],bound["both_origins"]),(8,4))
                self.assertEqual(bound["increase"],16)

    def test_positive_margin_change_without_correct_switch(self):
        items = {c:dict(sent="a",margin=-4. if c in analysis.SINGLES else -1.) for c in analysis.audit.FRESH}
        result = analysis.evaluate(items," k ")
        for kind in analysis.KINDS:
            counts = result[kind]["totals"]
            self.assertEqual((counts["increase"],counts["correct_switch"],counts["a_a"]),(24,0,24))
        self.assertEqual(result["points"],24)
        self.assertEqual(len(result["compatible"]),6)
        aggregate = analysis.summarize([result,result])
        self.assertEqual(aggregate["mixed"]["totals"]["increase"],48)
        self.assertEqual(aggregate["mixed"]["origin"]["first"]["increase"],24)
        self.assertEqual(aggregate["equal"]["totals"]["above_8_switches"],0)

    def test_silence_reversals_and_changed_order(self):
        silent = {c:dict(sent=None,margin=0.) for c in analysis.audit.FRESH}
        result = analysis.evaluate(silent," k ")
        x = result["equal"]["totals"]
        self.assertEqual((x["silent"],x["both_wrong"],x["reversed"],x["equal"]),(24,24,0,24))
        reversed_keys = {c:dict(sent="d",margin=1.) if c in analysis.SINGLES else dict(sent="a",margin=-1.)
                         for c in analysis.audit.FRESH}
        self.assertEqual(analysis.evaluate(reversed_keys," k ")["mixed"]["totals"]["reversed"],24)
        reversed_keys["e e"]["margin"] = 2.
        with self.assertRaises(ValueError):
            analysis.evaluate(reversed_keys," k ")

    def test_layout_and_exclusion_of_first_blind_position(self):
        for seed in (7811,7813):
            rows,test = snapshot(seed)
            result = analysis.assess(rows,test,seed,32,65536)
            self.assertEqual(result["points"],48)
            self.assertEqual(result["compatible"],[])
            for kind in analysis.KINDS:
                counts = result[kind]["totals"]
                self.assertEqual((counts["correct_switch"],counts["both_origins"]),(24,12))
                nofirst = result[kind]["without_first"]
                self.assertEqual((nofirst["correct_switch"],nofirst["complete_pairs"]),
                                 (24,12) if seed==7811 else (22,10))
            rows[0]["net"]["choice"] ^= 1
            with self.assertRaises(ValueError):
                analysis.assess(rows,test,seed,32,65536)
            rows.reverse()
            with self.assertRaises(ValueError):
                analysis.assess(rows,test,seed,32,65536)


if __name__=="__main__":
    unittest.main()
