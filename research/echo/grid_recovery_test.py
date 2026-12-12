"""E13. Preserve action order across frozen tests while substituting only post-action images."""
from collections import Counter
from contextlib import contextmanager
from types import SimpleNamespace
import unittest

from . import grid_recovery as recovery
from .revision_score import WINDOW,free


class Recovery(unittest.TestCase):
    def test_one_shift_even_across_probe_boundaries(self):
        actions = [dict(sent="d" if i in (0,3,15,59) else "a") for i in range(60)]
        shifted = recovery.effects(actions)
        self.assertEqual(Counter(shifted),Counter(a=56,d=4))
        self.assertEqual([i for i,v in enumerate(shifted) if v=="d"],[0,1,4,16])
        for bad in [actions[:-1],actions+[actions[0]]]:
            with self.assertRaises(ValueError):
                recovery.effects(bad)
        with self.assertRaises(ValueError):
            recovery.effects(actions[:-1]+[dict(sent="q")])

    def test_clock_and_post_action_visibility(self):
        rec = SimpleNamespace(table="ad",binary=None,templates={None:0,"a":1,"d":2},
                              effects={None:[],"a":[1],"d":[2]},files=["blank","a","d"])
        for arm,image in (("V","a"),("Y","d"),("C","blank")):
            @contextmanager
            def process(binary,source,mode,target):
                start = 276*WINDOW+1
                def decide(*keys):
                    self.assertEqual(keys,("blank",)*4)
                    return dict(choice=0,noise=dict(at=start+10000))
                def observe(effect):
                    self.assertEqual(effect,image)
                    return dict(choice=0,start=start,end=start+WINDOW-1,views=[[],[],[]],
                                consequence=rec.effects[None if image=="blank" else image])
                yield decide,observe,0
            inputs = rec,None,None,process,arm,16,17,["d"] if arm=="Y" else []
            row, = free(*inputs,offset=260)
            self.assertEqual(row["sent"],"a")
            with self.assertRaises(ValueError):
                free(*inputs)

    def test_first_and_persistent_are_not_the_same(self):
        series = [dict(d=dict(sent=k),sent="a",shown=None) for k in "adadd"]
        result = recovery.revision_onset.onset(series,"d")
        self.assertEqual((result["first"],result["lasting"],result["correct"]),(2,4,3))
        self.assertIsNone(recovery.revision_onset.onset(series[:3],"d")["lasting"])
