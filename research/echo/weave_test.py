"""E12. The partner learns only from actual exercise responses, including silence."""
from collections import Counter
import itertools
import unittest

from . import contrast, weave


class WeaveTest(unittest.TestCase):
    def play(self,arm,first=(None,)*8):
        rows = []
        def perform(j,cue,example=None):
            self.assertEqual(len(rows),j)
            self.assertIn(cue,weave.TRAIN)
            rows.append((cue,example))
            return first[weave.TRAIN.index(cue)] if j<8 else ("a" if j%5 else "d")
        mask = weave.practice(arm,56,perform)
        self.assertEqual(len(rows),56)
        for start in range(0,56,8):
            part = rows[start:start+8]
            self.assertCountEqual([c for c,_ in part],weave.TRAIN)
            for cue,example in part:
                shown = start not in (0,48) and mask[weave.TRAIN.index(cue)]
                self.assertEqual(example,contrast.target(cue) if shown else None)
        return rows,mask

    def test_equal_material_for_every_error_pattern(self):
        for bits in itertools.product((False,True),repeat=8):
            first = tuple(None if err else contrast.target(c) for c,err in zip(weave.TRAIN,bits))
            j,jm = self.play("J",first)
            h,hm = self.play("H",first)
            self.assertEqual(jm,hm)
            self.assertEqual(hm,bits)
            self.assertEqual((j[:8],j[-8:]),(h[:8],h[-8:]))
            self.assertEqual(Counter(j),Counter(h))

    def test_rare_answer_and_ties(self):
        teacher = weave.Partner()
        self.assertEqual(teacher.choose(weave.TRAIN),"ll")
        teacher.observe("g ","d")
        self.assertEqual(teacher.choose(["g ","ll"]),"ll")
        teacher.observe("ll","a")
        self.assertEqual(teacher.choose(["g ","ll"]),"g ")
        teacher.observe("ll","d")
        self.assertEqual(teacher.choose(["g ","ll"]),"ll")
        teacher.observe("g ","a")
        teacher.observe("ll",None)
        self.assertEqual(teacher.choose(["g ","ll"]),"g ")
        with self.assertRaises(ValueError):
            teacher.observe("c f","d")
        with self.assertRaises(ValueError):
            teacher.choose([])

    def test_unassisted_and_controls(self):
        direct,_ = self.play("I")
        self.assertEqual([c for c,_ in direct],list(weave.TRAIN)*7)
        reverse,mask = self.play("N")
        self.assertEqual([c for c,_ in reverse],list(reversed(weave.TRAIN))*7)
        self.assertFalse(any(mask))
        for arm in ("N","A","F","B"):
            with self.assertRaises(ValueError):
                weave.live(arm,56,lambda *_:None)

    def test_probes_include_only_new_positions_and_registered_leaves(self):
        self.assertEqual(len(set(weave.DISPLAYS)),72)
        self.assertEqual(len(weave.NEW),28)
        self.assertFalse(set(weave.NEW)&set(contrast.DISPLAYS))
        self.assertEqual({len(k) for k in weave.NEW},{3})
        self.assertEqual(Counter(map(weave.expected,weave.NEW)),{"a":12,"d":16})
        self.assertEqual(sum(r[3] for r in weave.units()),456)
        for _,_,phase,_,parent,child in weave.units():
            self.assertTrue(child is None if phase=="blind" else parent=="V64")
