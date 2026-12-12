"""E10. A visible effect may be shifted, but it never chooses the motor."""
from collections import Counter
from contextlib import contextmanager
from types import SimpleNamespace
from unittest import TestCase

from . import revision_score as score


class RevisionScoreTests(TestCase):
    def test_each_interval_rotates_only_its_own_effects(self):
        blocks = [["a",None,"a","d"],["d","a",None]]
        shifted = [score.shift(b) for b in blocks]
        self.assertEqual(shifted,[["d","a",None,"a"],[None,"d","a"]])
        self.assertEqual(list(map(Counter,blocks)),list(map(Counter,shifted)))
        self.assertNotEqual(sum(shifted,[]),score.shift(sum(blocks,[])))
        for bad in ([],["x"]):
            with self.assertRaises(ValueError):
                score.shift(bad)

    def test_actions_are_selected_before_the_branch_specific_screen(self):
        rec = SimpleNamespace(table="da",binary="echo",templates={None:0,"a":1,"d":2},
                              effects={None:[],"a":[1],"d":[2]},files=["blank","a","d"])
        for arm,shown in (("V",["a","d",None]),("C",[None]*3),("Y",[None,"a","d"])):
            calls = []
            @contextmanager
            def fake_run(binary,source,mode,target):
                self.assertEqual(mode,"free")
                def decide(*keys):
                    self.assertEqual(keys,("blank",)*4)
                    self.assertEqual(len(calls)%2,0)
                    j = len(calls)//2
                    calls.append("decision")
                    return dict(choice=(1,0,None)[j],noise={"at":(136+16+j)*score.WINDOW+10001})
                def observe(image):
                    self.assertEqual(calls[-1],"decision")
                    j = len(calls)//2
                    self.assertEqual(image,shown[j] or "blank")
                    calls.append("effect")
                    offset = 136+16+j
                    return dict(start=offset*score.WINDOW+1,end=(offset+1)*score.WINDOW,
                                choice=(1,0,None)[j],views=[[],[],[]],consequence=rec.effects[shown[j]])
                yield decide,observe,1
            rows = score.free(rec,None,None,fake_run,arm,16,19,shown if arm=="Y" else [])
            self.assertEqual([r["sent"] for r in rows],["a","d",None])
            self.assertEqual([r["shown"] for r in rows],shown)
            self.assertEqual(calls,["decision","effect"]*3)

    def test_scoring_keeps_identity_and_transfer_separate(self):
        replies = {c:score.revision.expected(c) for c in score.revision.DISPLAYS}
        stats = score.scores(replies)
        self.assertEqual((stats["identity"],stats["trained"],stats["new"],stats["silent"]),(2,3,28,2))
        replies.update(a="d",d="a")
        swapped = score.scores(replies)
        self.assertEqual((swapped["identity"],swapped["trained"],swapped["new"]),(0,3,28))
        del replies[" "]
        with self.assertRaises(ValueError):
            score.scores(replies)

    def test_control_cannot_take_another_arms_image_list(self):
        with self.assertRaisesRegex(ValueError,"donor"):
            score.free(None,None,None,None,"C",0,16,[None]*16)
        with self.assertRaisesRegex(ValueError,"donor"):
            score.free(None,None,None,None,"Y",16,64,[None]*64)
