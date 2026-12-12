"""E14. Separate instruction from blind choice and check both cue timings."""
from copy import deepcopy
import random
import unittest

from . import field_audit, span, span_audit as check
from .transfer_audit import WINDOW


def history(arm,answers):
    rows = []
    def reply(j,cue,example,feedback):
        rows.append(dict(cue=cue,example=example,feedback=feedback,sent=answers[j]))
        return answers[j]
    span.practice(arm,24,reply)
    return rows


class SpanAudit(unittest.TestCase):
    def test_schedule(self):
        for seed in range(24):
            answers = random.Random(seed).choices(["a","d",None],k=24)
            for key in "DLHN":
                rows = history(key,answers)
                self.assertEqual(check.examples(key,rows),sum(r["example"] is not None for r in rows))
        for seed in (7811,7813):
            self.assertEqual(check.probes(seed),span.probes(seed))
        self.assertEqual(list(check.blocks()),list(span.units()))

    def test_reject_stale_response_hint_and_mistimed_example(self):
        rows = history("H",["a"]*24)
        for i,k,v in [(0,"sent","d"),(1,"example","d"),(3,"feedback","p"),(12,"example","a"),
                      (13,"example",None),(23,"cue","ei "),(23,"example","a")]:
            altered = deepcopy(rows)
            altered[i][k] = v
            with self.assertRaises(ValueError):
                check.examples("H",altered)
        for arm in ("B","F",""):
            with self.assertRaises(ValueError):
                check.examples(arm,rows)

    def test_independent_lag_cache_and_motor_spikes(self):
        verify = check.Numerical("ad",None,None,None,width=0,wiring=101)
        verify.changes = {("",""):[],("","g  "):[2],("g  ","g  a"):[3]}
        def submit(gap,at,extra=()):
            net = dict(start=1,end=WINDOW,choice=None,drive=[0.,0.],views=[[],[2],[3]],active=[2],
                       consequence=[],spikes=[[at,2],[601,3],*extra],neurons=field_audit.EXTRA,
                       synapses=2,edges=[0,0],formed=0,increase=0,decrease=0,removed=0,movement=0.)
            item = dict(cue="g  ",example="a",net=net,sent=None)
            verify.packet(item,field_audit.Plasticity(),"lesson",1,[],None,gap=gap)
        submit(300,301)
        with self.assertRaises(ValueError):
            submit(600,301)
        with self.assertRaises(ValueError):
            submit(600,1,[[621,field_audit.MOTOR]])
        submit(600,1)
        with self.assertRaises(ValueError):
            submit(300,1)
