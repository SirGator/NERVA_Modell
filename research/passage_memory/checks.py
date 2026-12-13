"""Numerical, separation, trace and selective-answer tests for the pinned environment."""
import json
import os
from pathlib import Path
import subprocess
import unittest

import numpy as np
import torch

from . import assess, corpus as c, evidence, features as ft, integreat, location, model, native

BINARY = os.environ.get("PASSAGE_BINARY")


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)

    def test_token_alignment(self):
        row = ft.Sequence("Ein Mann mit Hut.",{})
        self.assertEqual(row.label(("ann",5)),(1,1))
        self.assertEqual(row.cut(1,3),"Mann mit Hut")
        for a,b in ((-1,2),(4,1),(3,7)):
            with self.assertRaises(ValueError):
                row.cut(a,b)

    def test_lexicon_excludes_answers(self):
        r = c.Example(1,c.Input("Text","Frage?"),(("Fremd "*10,0),))
        self.assertNotIn("fremd",ft.lexicon([r]))

    def test_no_padding_information(self):
        torch.manual_seed(4)
        inp = ft.Inputs({})
        a = inp.pair(c.Input("Gepäck am Flughafen.","Wo?"))
        b = inp.pair(c.Input("Ein viel längerer Text mit weiteren Angaben.","Welche Angabe?"))
        net = model.Reader(2,False).eval()
        v,_ = net(*ft.batch([a,b],False))
        x,_ = net(*ft.batch([a],False))
        self.assertTrue(torch.allclose(x[0],v[0,:x.shape[1]],atol=2e-6))

    def test_signal_gradients(self):
        torch.manual_seed(12)
        signal = torch.randn(2,13,4,requires_grad=True)
        loss = model.objective(signal,torch.ones(2,13,dtype=torch.bool),torch.tensor([[2,6],[1,1]]))
        loss.backward()
        self.assertTrue(torch.isfinite(signal.grad).all())
        self.assertTrue((signal.grad.abs().sum((0,1))>0).all())

    def test_all_spans_and_mask(self):
        rng = np.random.default_rng(411)
        for n in (1,9,129,433):
            x = rng.normal(size=(1,n+1,4)).astype(np.float32)
            x[0,-1] = 100.
            mask = torch.arange(n+1)[None,:]<n
            scores = model.all_pairs(torch.from_numpy(x),mask)[0]
            maximum = native.exhaustive(x[0,:n],"full")[0]
            self.assertEqual(divmod(int(scores.argmax()),n+1),maximum[1:])
            self.assertAlmostEqual(float(scores.max()),maximum[0],delta=1e-4)

    def test_same_page_and_question_groups(self):
        def row(i,p,t,q):
            return dict(id=i,city="Ort",pageId=p,context=t,question=q)
        samples = [row(3,14,"A","Was?"),row(4,14,"B","Wo?"),row(2,52,"C","wo?"),
                   row(5,3," C ","Wer?")]
        self.assertEqual(len(set(integreat.grouped(samples))),1)
        self.assertEqual(integreat.group_ids(samples),[2]*4)

    def test_exact_line_range(self):
        text = "Titel\r\nErste Zeile\nZweite"
        start = text.index("Erste")
        self.assertEqual(location.lines(text,start,text.index("\n",start)),(1,1))
        self.assertEqual(location.lines(text,start,len(text)),(1,2))
        self.assertFalse(location.credited((1,3),{1,3}))
        self.assertTrue(location.credited((1,2),{1,2,4}))

    def test_abstention_does_not_count_as_a_correct_location(self):
        outcomes, hits = location.errors([(1,1)]*5,[{1},set(),{2},{1},set()],[0.,-1.,1.,-1.,1.])
        self.assertEqual(hits.tolist(),[1,1,0,0,0])
        self.assertEqual(outcomes["marked"],1)
        self.assertEqual(outcomes["output_marked"],1/3)
        self.assertEqual(outcomes["accuracy"],2/5)

    def test_rotation_never_crosses_context(self):
        rows = [c.Example(i,c.Input(a,b),()) for i,(a,b) in enumerate(
            [("a","u"),("b","v"),("a","w"),("c","u"),("c","u")])]
        self.assertEqual(assess.rotated(rows),[(0,2),(2,0)])

    def test_percentile_resamples_articles(self):
        rows = [c.Example(i,c.Input(f"T{i//2}\n{i}","x"),(("ja",0),)) for i in range(8)]
        score = assess.paired_articles(rows,["ja"]*8,["nein"]*8)
        self.assertEqual((score["articles"],score["percentile95"]),(4,[1.,1.]))

    def test_balanced_rejection(self):
        self.assertEqual(evidence.quality([True,False],[0.,0.])["balanced"],.5)
        self.assertEqual(evidence.quality([True,False],[1.,-1.])["balanced"],1.)
        self.assertEqual(evidence.quality([True,False],[0.,0.])["auc"],.5)

    def test_perfect_subgroup_not_entire_sample(self):
        rows = [c.Example(i,c.Input("A","X"),(("ja",0),)) for i in range(2)]
        choices = [dict(answer="ja",margin=2.),dict(answer="nein",margin=.1)]
        out = assess.selective(rows,choices,1.)
        self.assertEqual(out["high"]["exact"],1.)
        self.assertEqual(out["low"]["exact"],0.)

    @unittest.skipUnless(BINARY,"set PASSAGE_BINARY for compiled simulation")
    def test_runner_and_peak_against_all_pairs(self):
        rng = np.random.default_rng(5)
        values = [rng.normal(size=(n,4)).astype(np.float32) for n in (1,2,17,100,777)]
        for mode in ("full","word","no_inner"):
            choices = native.select(BINARY,values,mode,trace=True)
            for x,result in zip(values,choices,strict=True):
                audit = native.compare(x,mode,result)
                self.assertTrue(audit["same"])
                self.assertLess(audit["absolute_error"],1e-4)
                self.assertLess(audit["gap_error"],1e-4)

    @unittest.skipUnless(BINARY,"set PASSAGE_BINARY for compiled simulation")
    def test_motor_training(self):
        entries = [dict(activation=[float(x)]) for x in (2,1,-1,-2)]
        labels = [True,True,False,False]
        gate = evidence.learn(BINARY,entries,labels,"activation")
        out = evidence.predict(BINARY,entries,gate)
        self.assertEqual([v>=0 for v in out],labels)

    @unittest.skipUnless(BINARY,"set PASSAGE_BINARY for compiled simulation")
    def test_native_label_injection_rejected(self):
        for command,fields in (("passage",dict(currents=[[1,2,3,4]])),
                               ("evidence-test",dict(weights=[1.],cues=[[0]]))):
            proc = subprocess.run([Path(BINARY).resolve(),command],text=True,capture_output=True,
                                  input=json.dumps(dict(fields,answer="x"))+"\n")
            self.assertNotEqual(proc.returncode,0)
            self.assertEqual(proc.stdout,"")
