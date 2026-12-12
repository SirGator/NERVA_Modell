"""E13. Check the external readout with synthetic fixed observations."""
import math
import random
import unittest

from . import grid_columns as columns


def margins(single,pair):
    return {c:single if columns.label(c)=="a" else pair
            for c in [*columns.audit.TRAIN,*columns.audit.FRESH]}


def fixture(seed):
    rows,replies = [],{}
    for j,c in enumerate(columns.audit.probes(seed)):
        choice = int(seed==7813)
        values = [5.,1.] if columns.label(c)=="a" else [5.,4.]
        if choice:
            values.reverse()
        offset = (200+j)*columns.WINDOW
        net = dict(drive=values,choice=choice,views=[[],[1],[]],active=[1],
                   start=offset+1,end=offset+columns.WINDOW,**dict.fromkeys(columns.FROZEN,0))
        rows.append(dict(cue=c,sent="a",net=net))
        replies[c] = "a"
    return rows,dict(replies=replies,practice=6,fresh=12)


class ColumnsTest(unittest.TestCase):
    def test_constant_action_can_have_perfect_additions(self):
        values = margins(-4.,-1.)
        data = columns.analyze(values,dict.fromkeys(values,"a"))
        self.assertEqual(data["fit"],dict(a=-4.,d=-1.,threshold=-2.5))
        self.assertEqual([data["fresh"][k]["hits"] for k in ("recorded","zero","external")],[12,12,24])
        self.assertEqual((data["direct"]["wins"],data["all_pairs"]["wins"],data["upper_bound"]),(24,144,24))
        self.assertTrue(all(x["delta"]==3. for x in data["additions"]))
        totals = columns.summarize([data,data])
        self.assertEqual(totals["better_than_recorded"]["wins"],2)
        self.assertTrue(all(x["wins"]==4 for x in totals["by_pair"].values()))

    def test_fresh_margins_do_not_control_cut_or_direction(self):
        values = margins(2.,-2.)
        recorded = {c:columns.predict(v,0.) for c,v in values.items()}
        first = columns.analyze(values,recorded)
        self.assertEqual(first["fit"]["threshold"],0.)
        self.assertEqual(first["fresh"]["external"]["hits"],0)
        self.assertEqual(first["upper_bound"],12)
        for c in columns.audit.FRESH:
            values[c] = 100. if c in columns.PAIRS else 0.
            recorded[c] = columns.predict(values[c],0.)
        second = columns.analyze(values,recorded)
        self.assertEqual(first["fit"],second["fit"])
        self.assertEqual(second["fresh"]["external"]["silent_or_tied"],12)
        self.assertEqual(second["fresh"]["external"]["hits"],12)
        with self.assertRaises(ValueError):
            columns.cut(values)
        with self.assertRaises(ValueError):
            columns.cut(dict.fromkeys(columns.audit.TRAIN,math.nan))

    def test_unchanged_constituent_and_exact_positions(self):
        rows = columns.direct(margins(-4.,-1.))
        self.assertEqual(len({(r["single"],r["pair"]) for r in rows}),24)
        for r in rows:
            kept = columns.LOCATIONS.index(r["kept"])
            added = columns.LOCATIONS.index(r["added"])
            self.assertNotEqual(added,kept)
            self.assertEqual(r["single"][kept],r["pair"][kept])
            self.assertNotEqual(r["single"][kept]," ")
            self.assertEqual(r["single"][added]," ")
            self.assertNotEqual(r["pair"][added]," ")
        self.assertEqual({r["single"] for r in rows if r["pair"]=="k u"},{"k  ","  u"})

    def test_upper_bound_including_ties(self):
        values = margins(-1.,-1.)
        tied = columns.analyze(values,dict.fromkeys(values,"a"))
        self.assertEqual((tied["direct"]["ties"],tied["all_pairs"]["ties"],tied["upper_bound"]),(24,144,12))
        self.assertEqual(tied["fresh"]["external"]["hits"],0)
        rng = random.Random(13)
        for _ in range(50):
            sample = {c:rng.randrange(-3,4) for c in columns.audit.FRESH}
            n = sum(r["delta"]>0 for r in columns.direct(sample))
            m = sum(sample[p]>sample[s] for s in columns.SINGLES for p in columns.PAIRS)
            limit = columns.ceiling(n,m)
            for i in range(-8,9):
                observed = {c:columns.predict(v,i/2) for c,v in sample.items()}
                self.assertLessEqual(columns.score(columns.audit.FRESH,observed)["hits"],limit)

    def test_motor_layout_clock_and_freeze(self):
        cases = [columns.assess(*fixture(seed),seed,200) for seed in (7811,7813)]
        self.assertEqual(cases[0],cases[1])
        for key,value in (("views",[[2],[1],[]]),("choice",1),("start",1),("movement",.01)):
            rows,stats = fixture(7811)
            rows[1]["net"][key] = value
            with self.subTest(field=key),self.assertRaises(ValueError):
                columns.assess(rows,stats,7811,200)
        rows,stats = fixture(7811)
        rows.reverse()
        with self.assertRaises(ValueError):
            columns.assess(rows,stats,7811,200)


if __name__=="__main__":
    unittest.main()
