from copy import deepcopy
import unittest

from . import interference_study as lab, interference_audit as audit


class Timings(unittest.TestCase):
    def test_only_external_backspaces_in_disturbed_arm(self):
        for test in (False, True):
            windows = [lab.treatment(test,arm,slot) for arm,_,rows in lab.schedule(test)
                       for _ in rows for slot in range(17)]
            self.assertEqual(len(windows),408 if test else 272)
            self.assertEqual(sum(r[2] for r in windows),0 if test else 64)
            self.assertEqual([r[3] for r in windows if r[3]],[] if test else [["backspace"]]*32)
            self.assertTrue(all(not r[2] or (r[0]=="own") for r in windows))
        for arm in lab.TRAIN:
            self.assertEqual(lab.treatment(False,arm,16),("feedback",False,False,[]))

    def event(self, sent, copy, origin="interference", gap=55000):
        events = audit.k.Events.__new__(audit.k.Events)
        events.last = 0
        events.rows = iter([dict(t=200000,origin=origin,type="keys",values=["backspace"]),
                            dict(t=200000+gap,origin=origin,type="keys",values=[])])
        row = dict(i=6,trial=0,slot=6,arm="erase",episode=0,perturb=["backspace"],
                   sent=sent,after="typed",captured=180000)
        nxt = dict(trial=0,slot=7,t=600000,executed=copy,image="blank")
        records = []
        clock = audit.check_interruption(row,nxt,events,records,False)
        events.finish()
        return clock,records

    def test_never_return_lab_key(self):
        for action in ([],["a"],["ret"],["backspace"]):
            clock,records = self.event(action,action)
            self.assertEqual(clock,535000)
            self.assertEqual(records[0]["own"],action)
        for args in (([],["backspace"]),(["a"],[]),([],[],"neuronal"),([],[],"interference",54999)):
            with self.assertRaises(ValueError):
                self.event(*args)

    def test_history_until_first_treatment(self):
        rows = [dict(net=dict(bins=[],local=dict(up=0)),sent=[],image="a",sensor="b",
                     after="c",executed=[],external=[]) for _ in range(272)]
        new = deepcopy(rows)
        new[143].update(image="d",sensor="e")
        self.assertEqual(audit.common(new)["image"],7)
        new[142]["sent"] = ["b"]
        with self.assertRaises(ValueError):
            audit.common(new)
