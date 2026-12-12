"""E10 pilot. Exercise identities, reversal criteria and independent timing checks."""
from types import SimpleNamespace
from unittest import TestCase

from . import revision_pilot as pilot


class RevisionTests(TestCase):
    def test_orders_do_not_restart_at_probes(self):
        for seed,order in ((7811,"ad"),(7813,"da")):
            for arm,cues in (("alternate",order*48),("ad","a"*96),("da","d"*96)):
                rows = [pilot.presentation(seed,arm,j) for j in range(96)]
                self.assertEqual("".join(c for c,_ in rows),cues)
                self.assertTrue(all({a,b}==set("ad") for a,b in rows))
        for args in ((7811,"correct",3),(7813,"alternate",96),(7811,"ad",-1)):
            with self.assertRaises(ValueError):
                pilot.presentation(*args)

    def test_a_reversal_requires_initial_success_and_a_non_silent_switch(self):
        before = {"a":"a","d":"d"}
        self.assertEqual(pilot.classification(before,dict(a="d",d=None)),
                         dict(reversed=["a"],correct=[],silent=["d"]))
        self.assertEqual(pilot.classification(dict(a="d",d=None),dict(a="d",d="a"))["reversed"],[])
        with self.assertRaises(ValueError):
            pilot.classification(before,dict(a="b",d="a"))

    def test_spacing_refractory_suppression_and_late_motor_readout(self):
        check = SimpleNamespace(table="ad",outgoing=[[] for _ in range(3)],fixed={},
                                sensors=lambda a,b:{"a":[0,1],"ad":[1,2],"":[]}[b])
        for gap in pilot.GAPS:
            net = dict(start=1,end=pilot.WINDOW,choice=None,drive=[0.,0.],views=[[],[0,1],[1,2]],
                       active=[0,1],consequence=[],spikes=[[601-gap,0],[601-gap,1],[601,2]],
                       formed=0,removed=0,increase=0,decrease=0,movement=0,edges=[0,0],
                       neurons=pilot.field.EXTRA+pilot.PAIR[0],synapses=0)
            row = dict(cue="a",example="d",net=net,sent=None)
            state = pilot.field.Plasticity()
            pilot.check_packet(check,state,row,gap,[],{})
            self.assertEqual(state.end,pilot.WINDOW)
            for change in (dict(start=2),dict(spikes=net["spikes"]+[[601,1]]),
                           dict(drive=[0.1,0]),dict(end=pilot.WINDOW+1)):
                with self.assertRaises(ValueError):
                    pilot.check_packet(check,pilot.field.Plasticity(),
                                       dict(row,net=dict(net,**change)),gap,[],{})
