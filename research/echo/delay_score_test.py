"""E9d. The tutor sees only the displayed choice. Counterfactual outputs are discarded."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import delay_compare, delay_score


class Simulated:
    binary = "mock"
    templates = {None:"","a":"a","d":"d"}

    @staticmethod
    def step(decide,observe,screens):
        return decide(screens),{}


class DelayScoreTest(unittest.TestCase):
    def exercise(self,arm):
        calls = []
        @contextmanager
        def fake(binary,source,mode,target,lead):
            previous = source.read_text()
            def decide(screens):
                calls.append((previous,screens,lead))
                key = "a" if screens[1]=="p" else "d"
                target.write_text(previous+key)
                return key
            yield decide,None,1
        with TemporaryDirectory() as name,patch.object(delay_score,"RUN",fake):
            work = Path(name)
            initial = work/"x0"
            initial.write_text("")
            images = {s:s for s in ("","x "," x","xx","x a"," xa","xxd","p","q")}
            history,trials = delay_score.train(Simulated(),images,initial,1200,arm,work,work)
            self.assertEqual((work/(arm+".nvm")).read_text(),"".join(r["sent"] for r in history))
            self.assertEqual(len(history),24)
            self.assertEqual(len(trials),16)
            self.assertEqual(len(calls),56)
            self.assertEqual(initial.read_text(),"")
            self.assertTrue(all(lead==1200 for _,_,lead in calls))
            for j,item in enumerate(history):
                previous = history[j-1]["sent"] if j else None
                expected = delay_compare.feedback(arm,j,previous)
                self.assertEqual(expected,{k:item[k] for k in expected})
                step = [prior for prior,_,_ in calls if len(prior)==j]
                self.assertEqual(step,["".join(v["sent"] for v in history[:j])]*(3 if j%3 else 1))
            return history

    def test_follow_actual_visible_key(self):
        for arm in "NPQS":
            with self.subTest(arm=arm):
                self.exercise(arm)

    def test_distinguish_absent_previous_error_opportunities(self):
        steps = delay_compare.progress(self.exercise("N"))
        self.assertEqual(steps[0]["prior"],dict(right=0,wrong=0,silent=0))
        self.assertEqual(steps[2]["prior"],dict(right=4,wrong=4,silent=0))
        self.assertEqual(steps[2]["successful"],dict(right=4,wrong=0,silent=0))

    def test_silence_gets_example_only_in_second_window(self):
        self.assertEqual(delay_compare.feedback("P",4,None)["example"],"d")
        self.assertIsNone(delay_compare.feedback("Q",5,None)["example"])
