"""Protocol tests for context, scoring and native voting."""
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import unittest

import numpy as np
import torch

from passage_memory import corpus as c, features as ft, native
from . import agreement, brief, develop, external, pairs, reader, score, vote


BINARY = os.environ.get("CONTEXT_BINARY")


class ContextTest(unittest.TestCase):
    def test_windows(self):
        for n,m in product([1,62,64,76,182,511,2200],[1,21,60]):
            windows = list(pairs.windows(n,m))
            self.assertEqual((windows[0][0],windows[-1][1]),(0,n))
            self.assertTrue(all(b-a+4+m<=128 for a,b in windows))
            self.assertTrue(all(x[1]-y[0]==32 for x,y in zip(windows,windows[1:])))
        with self.assertRaises(ValueError):
            list(pairs.windows(1,61))

    def test_sources_distinguished(self):
        self.assertNotEqual(pairs.address(c.Input("a","bc")),pairs.address(c.Input("ab","c")))
        self.assertNotEqual(pairs.address(c.Input("Text","A")),pairs.address(c.Input("Text","B")))

    def test_word_alignment(self):
        v = np.eye(384,dtype=np.float32)[:4]
        m = pairs.aggregate("Äpfel, 7",[(0,1),(1,5),(5,6),(7,8)],v)
        self.assertEqual(m.shape,(3,384))
        np.testing.assert_allclose(m[0,:2],[2**-.5,2**-.5],atol=.001)
        self.assertEqual((m[1,2],m[2,3]),(1.,1.))

    def test_neighbours_and_right_padding(self):
        x = torch.tensor([[[1.],[2.],[3.],[99.]]])
        valid = torch.tensor([[[True],[True],[True],[False]]])
        expected = torch.tensor([[[0.,2.5],[1.,3.],[1.5,0.],[0.,0.]]])
        actual = reader.regions(x,valid,(2,))
        torch.testing.assert_close(actual,expected)
        torch.testing.assert_close(actual[:,:3],reader.regions(x[:,:3],valid[:,:3],(2,)))

    def test_batch_masks(self):
        torch.manual_seed(4)
        torch.set_num_threads(1)
        encode = lambda t:np.zeros((len(c.words(t)),384),dtype=np.float16)
        prepare = lambda p:np.vstack([encode(p.context),encode(p.question)])
        store = ft.Inputs({},encode)
        x = reader.item(store,prepare,c.Input("Äpfel, Birnen.","Was?"))
        y = reader.item(store,prepare,c.Input("Der Bahnhof wurde 2012 gebaut.","In welchem Jahr?"))
        net = reader.Reader(2).eval()
        with torch.inference_mode():
            a,_ = net(*reader.batch([x]))
            b,valid = net(*reader.batch([x,y]))
        self.assertEqual(int(valid[0].sum()),4)
        torch.testing.assert_close(a[0],b[0,:4],atol=2e-6,rtol=1e-5)

    def test_grid_order(self):
        self.assertEqual(len(vote.GRID),30)
        choices = develop.select({k:{"f1":.1} for k in ["first","second",*vote.GRID]})
        self.assertEqual(choices["selected"],"first")
        self.assertEqual(choices["together"],"keep-1-5")
        self.assertEqual(choices["recombined"],"join-0-5")

    def test_weight_rounding(self):
        for n in range(1,33):
            group = [(i,i,0.) for i in range(n)]
            units,exact = vote.allocation(group,8192,1.)
            self.assertEqual(int(units.sum()),8192)
            self.assertTrue((abs(units-exact)<1.).all())
            self.assertTrue((np.diff(units)<=0).all())

    def test_short_is_a_preference(self):
        self.assertEqual(len(vote.BRIEF),27)
        group = [(0,0,0.),(0,3,0.)]
        for weight,expected in enumerate(([30,30],[40,20],[48,12])):
            units,_ = vote.allocation(group,60,1.,weight)
            self.assertEqual(units.tolist(),expected)
        self.assertEqual(brief.length("Der lange Weg."),3)

    def test_questions_preserve_model_input(self):
        from .ask import questions
        self.assertEqual(list(questions(["  Wann?  ", "  ", "Wo?\t"])),["  Wann?  ", "Wo?\t"])
        self.assertEqual(list(questions([" Wann? \r\n","\t\n","Wo?\t\n"],stream=True)),
                         [" Wann? ","Wo?\t"])

    def test_equal_words_at_different_positions(self):
        x = dict(answer="Mai",start=0,end=3)
        y = dict(answer="Mai",start=6,end=9)
        row = dict(outputs=dict(first=x,second=y,selected=y))
        value,info = agreement.choose(row,"selected",0)
        self.assertEqual(value,y)
        self.assertFalse(info["common"])

    def test_shared_favourite(self):
        key = "join-2-15"
        x = dict(answer="Mai",start=0,end=3)
        y = dict(answer="im Mai",start=7,end=13)
        result = dict(start=2,end=3,units=[[1536,1280,1280]]*2)
        row = dict(outputs={"first":x,"second":x,key:y},
                   record=dict(first=[[0,0,1.]],second=[[0,0,1.]],votes=[result]))
        value,info = agreement.choose(row,key,0)
        self.assertEqual(value,x)
        self.assertEqual(info,dict(common=True,changed=True,certified=False))
        result["units"] = [[4096]]*2
        with self.assertRaises(ValueError):
            agreement.choose(row,key,0)
        row["outputs"][key] = x
        result.update(start=0,end=0)
        self.assertTrue(agreement.choose(row,key,0)[1]["certified"])

    def test_agreement_bound(self):
        for width in (1,2,7,32,65536):
            self.assertTrue(agreement.certificate(width,5462,2))
            self.assertFalse(agreement.certificate(width,4096,2))
            self.assertTrue(agreement.certificate(width,8192,0))
            self.assertFalse(agreement.certificate(width,4096,0))
        with self.assertRaises(ValueError):
            agreement.certificate(0,8192,0)

    def test_example_length_excludes_empty(self):
        for text,expected in [("...",False),("drei",True),("die drei Inseln",True),
                              ("der Weg zur Insel",False)]:
            row = external.Case("case","title",c.Input(text,"Was?"),((text,0),))
            self.assertEqual(brief.short(row),expected)

    def test_wrong_positions_or_question(self):
        v = external.Case("1","Titel",c.Input("Satz","Wort?"),(("Sat",0),))
        record = {"key":pairs.address(v.prompt),"outputs":{
            k:dict(start=0,end=3,answer="Sat") for k in ("first","second")}}
        settings = {"modes":{"selected":"first"}}
        self.assertEqual(score.assess([v],[["Satz","Wort?"]],[record],settings)["primary"]["f1"],1.)
        with self.assertRaises(ValueError):
            score.assess([v],[["Satz","Andere Frage"]],[record],settings)
        record["outputs"]["second"]["end"] = 4
        with self.assertRaises(ValueError):
            score.assess([v],[["Satz","Wort?"]],[record],settings)

    def test_paired_article_counts(self):
        a,b = [dict(f1=1.)]*3,[dict(f1=.5)]*3
        r = score.paired(["x","x","y"],a,b)
        self.assertEqual(r["articles"],2)
        self.assertEqual(r["interval"],[.5,.5])


@unittest.skipUnless(BINARY,"set CONTEXT_BINARY to the native context_read binary")
class NativeTest(unittest.TestCase):
    def test_exhaustive_and_vote(self):
        rng = np.random.default_rng(8320)
        pairs = [(rng.normal(size=(n,4)).astype("f"),rng.normal(size=(n,4)).astype("f"))
                 for n in (1,2,7,24,64,200)]
        records = vote.run(Path(BINARY),pairs,list(vote.GRID))
        for record,streams in zip(records,pairs,strict=True):
            for name,signal in zip(("first","second"),streams,strict=True):
                refs = native.exhaustive(signal,"full")
                for actual,(v,i,j) in zip(record[name][:2],refs,strict=True):
                    self.assertEqual(actual[:2],[i,j])
                    self.assertAlmostEqual(v,actual[2],delta=1e-4)
            for key,actual in zip(vote.GRID,record["votes"],strict=True):
                vote.audit(record,key,actual)

    def test_no_targets(self):
        invalid = dict(first=[[1,0,0,0]],second=[[1,0,0,0]],rules=[],answer=0)
        response = subprocess.run([BINARY],input=json.dumps(invalid)+"\n",text=True,capture_output=True)
        self.assertNotEqual(response.returncode,0)
        self.assertEqual(response.stdout,"")

    def test_all_short_rules_against_exact_arithmetic(self):
        rng = np.random.default_rng(8321)
        signals = [(rng.normal(size=(n,4)).astype("f"),rng.normal(size=(n,4)).astype("f"))
                   for n in (1,5,51)]
        for record in vote.run(Path(BINARY),signals,list(vote.BRIEF)):
            for key,actual in zip(vote.BRIEF,record["votes"],strict=True):
                result = vote.audit(record,key,actual)
                self.assertFalse(result["new"])


if __name__ == "__main__":
    unittest.main()
