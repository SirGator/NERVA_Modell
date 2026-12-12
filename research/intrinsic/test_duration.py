from collections import Counter
import unittest

from . import duration_study as lab, duration_replay as replay, duration_audit as audit
from .terminal_audit import PORTS


class Duration(unittest.TestCase):
    def test_equal_coverage_and_counterbalance(self):
        cases = replay.schedule()
        self.assertEqual(len(set((c.arm,c.task,c.cue,c.preview,c.visible) for c in cases)),108)
        self.assertEqual(sum(c.count for c in cases),720)
        for a,b in zip(cases[::2],cases[1::2],strict=True):
            self.assertEqual((a.arm,a.cue,a.task//2,a.preview,a.visible),
                             (b.arm,b.cue,b.task//2,b.preview,b.visible))
            self.assertEqual({a.task%2,b.task%2},{0,1})
        self.assertEqual(Counter(c.task%2 for c in cases[::2]),{0:27,1:27})

    def test_frozen_cue_and_free_keys(self):
        for preview,visible in lab.TIMES:
            c = lab.Case("matched",0,20,"w",preview,visible)
            p = PORTS.index(c.cue)
            seq = []
            for slot in range(c.count):
                ext = c.external(slot)
                before = "w" if preview<=slot<c.gate or slot>c.gate else ""
                sent = ["w"] if slot==c.gate else []
                after = ("w" if ext==["w"] or sent else "" if ext else before)
                charge = [0]*29
                if slot==c.gate:
                    charge[p] = 40209 if visible==1 else 24279
                tick = dict(relay=charge,motor=[0]*29)
                net = dict(dendritic=dict(current=[0]*29),local=dict(fired=[p] if slot==preview else []),
                           keys=sent,motor=[0]*29,bins=[tick]*32)
                seq.append(dict(arm=c.arm,trial=0,task=c.task,slot=slot,cue=[c.cue],sent=sent,external=ext,
                                image=before,after=after,net=net))
            self.assertEqual([r["external"] for r in seq if r["external"]],[["w"],["backspace"]])
            self.assertTrue(audit.score(c,seq)["once"])
            seq[c.gate]["net"]["bins"][0]["relay"][p] += 1
            with self.assertRaisesRegex(ValueError,"residual charge"):
                audit.score(c,seq)
