"""E9c. Synthetic checks for fixed ancestry and numerical retention verification."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import marker_compare as audit
from . import marker_score


def trial(i):
    keys = ("blank","p","q")
    previous = ("d",None,"a")[i%3]
    outcomes = {key:dict(sent=("a","d",None)[(i+j)%3],net=dict(drive=[0.,j])) for j,key in enumerate(keys)}
    return dict(i=i,arm="P",position=2,previous=previous,prior=("wrong","silent","right")[i%3],
                shown="p" if i%2 else "q",example=None if i%3==2 else "a",expected="a",outcomes=outcomes)


class MarkerCompareTests(TestCase):
    def test_scoring_with_silence_and_inverted_feedback(self):
        for arm in audit.marker.ARMS:
            records = [dict(trial(i),arm=arm) for i in range(8)]
            self.assertEqual(audit.summary(records),marker_score.compare(records))
            counts = audit.summary(records)["by_image"]
            self.assertEqual(counts["p"]["repeats"],5)
            self.assertEqual(counts["p"]["switches"],0)
            with self.assertRaisesRegex(ValueError,"missing"):
                audit.summary(records[:-1])

    def test_real_history_isolated_from_each_alternative(self):
        state = audit.field.Plasticity()
        state.end = 50000
        state.edges[1156,1] = .25
        state.pending[1156,1] = (311,True)
        branch = audit.copy_state(state)
        branch.edges[1156,1] = 0.
        branch.pending.clear()
        branch.end += 50000
        self.assertEqual(state.edges,{(1156,1):.25})
        self.assertEqual(state.pending,{(1156,1):(311,True)})
        self.assertEqual(state.end,50000)
        actual = dict(arm="P",i=7,j=7,expected="a",example="a",feedback=dict(text="q"))
        entry = audit.trial_info(actual,dict(sent=None),"source")
        self.assertEqual((entry["prior"],entry["source"],entry["shown"]),("silent","source","q"))

    def test_frozen_probe_checks_time_spikes_potentials_and_geometry(self):
        with patch.object(audit.field,"projection",return_value=[[]]*1152):
            check = audit.Numerical("ad","echo",{}, {})
        check.changes = {("",""):[],("","x"):[82],("x","x"):[]}
        state = audit.field.Plasticity()
        net = dict(start=1,end=50000,active=[82],views=[[],[82],[]],consequence=[],choice=None,
                   spikes=[[301,82]],drive=[0.,0.],edges=[0,0],neurons=17540,synapses=2,
                   **dict.fromkeys(audit.FROZEN,0))
        def probe(obj):
            return check.packet(dict(net=obj,sent=None),state,"blind",1,[],cue="x")
        self.assertEqual(probe(net),[])
        for change in (dict(spikes=[[300,82]]),dict(start=2),dict(drive=[.1,.1]),
                       dict(active=[10]),dict(views=[[3],[82],[]]),dict(synapses=3),dict(formed=1)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                probe(dict(net,**change))
        self.assertEqual(state.end,0)
        self.assertEqual(check.totals["potentials"],2)

    def test_free_residue_only_enters_the_first_blind_decision(self):
        cues = audit.mixed.probes(7811)
        probes = [dict(cue=c,sent=None,net=dict()) for c in cues]
        one = dict(net=dict(start=1),noise=dict(arrivals=[[7,0]]))
        inputs = [dict(step=0,blind=probes)]
        noise = {}
        last = 0
        for stop in audit.INTERVALS:
            rows = [one]*(stop-last)
            noise[stop] = audit.relative_arrivals(rows)
            inputs.append(dict(step=stop,free=rows,blind=probes,sha256="sha"))
            last = stop
        stats = dict.fromkeys(("0","32","128","512"),audit.scores(dict.fromkeys(cues)))
        calls = []
        class Check:
            def packet(self,item,state,phase,start,carry,**kwargs):
                if phase=="blind":
                    calls.append(carry)
                return ["tail"]
            def inspect(self,path,sha,state):
                return {}
        def run():
            return audit.retention(Check(),Path("x"),"N",audit.field.Plasticity(),inputs,stats,probes,noise)
        run()
        self.assertEqual([i for i,v in enumerate(calls) if v],[56,112,168])
        inputs[1]["free"][1] = dict(net=dict(start=1),noise=dict(arrivals=[[7,1]]))
        with self.assertRaisesRegex(ValueError,"background"):
            run()
