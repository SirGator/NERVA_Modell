"""Arithmetic witnesses for the E12 paired readouts. No simulator is invoked."""
import math
import unittest

from . import weave_position as w


class PositionTest(unittest.TestCase):
    def setUp(self):
        self.hidden = w.field.EXTRA
        self.state = w.field.Plasticity()
        self.state.edges = {(1,1):1.,(2,0):1.,(self.hidden,0):.1}

    def trial(self,spaced=False,start=1):
        p = 0 if spaced else 1
        cell = 2 if spaced else 1
        inputs = [{start+320:[.1]},{}]
        inputs[p][start+310] = [1.]
        net = dict.fromkeys(w.FROZEN,0)
        net.update(start=start,end=start+w.WINDOW-1,active=[cell],views=[[],[cell],[]],
                   spikes=[[start+300,cell],[start+310,self.hidden],
                           [start+720,w.field.COPY+p],[start+8000,3]],
                   neurons=self.hidden+1,choice=p,
                   drive=[w.lesson_audit.potential(v,start+620) for v in inputs])
        return dict(cue="c f" if spaced else "cf",sent="ad"[p],net=net)

    def test_controls_preserve_all_spaces_and_repetitions(self):
        self.assertEqual(len(set(w.CUES)),56)
        self.assertEqual(len(w.SINGLES),24)
        self.assertEqual(len(w.PAIRS),16)
        self.assertEqual(sum(pair[0]==pair[-1] for pair in w.SPACED),4)
        self.assertEqual(tuple(s[0]+s[2] for s in w.SPACED),w.PAIRS)
        for seed in (7811,7813):
            self.assertTrue(set(w.CUES)<=set(w.weave_audit.probes(seed)))
        self.assertEqual(w.paired([]),{"n":0})

    def test_common_events_cancel_after_key_mapping(self):
        before = self.state.edges.copy()
        events,values = {},{}
        for i in range(2):
            start = i*w.WINDOW+1
            r = self.trial(i,start)
            events[r["cue"]],values[r["cue"]] = w.readout(r,start,self.state,"ad",[])
        pair = w.difference("cf","c f",events,values,self.state,"ad")
        self.assertEqual(events["cf"],{(0,1),(10,self.hidden)})
        self.assertEqual((pair["old"],pair["new"]),("d","a"))
        self.assertAlmostEqual(pair["common"]["field"]["margin"],-.1/math.e)
        self.assertAlmostEqual(pair["lost"]["sensor"]["margin"],math.exp(-310/300))
        self.assertAlmostEqual(pair["gained"]["sensor"]["margin"],-math.exp(-310/300))
        self.assertEqual(pair["terms"]["field"],0.)
        self.assertEqual(self.state.edges,before)
        self.assertEqual(self.state.end,0)
        flipped = self.trial()
        flipped["sent"] = "a"
        _,item = w.readout(flipped,1,self.state,"da",[])
        self.assertEqual(item["margin"],-values["cf"]["margin"])

    def test_residual_is_separate_from_cue_evidence(self):
        r = self.trial(start=50001)
        r["net"]["drive"][0] = w.lesson_audit.potential({50000:[.2],50321:[.1]},50621)
        _,before = w.readout(r,50001,self.state,"ad",[(0,50000,.2)])
        _,after = w.readout(self.trial(),1,self.state,"ad",[])
        self.assertAlmostEqual(before["prior"]["a"],.2*math.exp(-621/300))
        self.assertEqual(after["paths"],before["paths"])
        case = dict(stages={k:dict(observations={"cf":v}) for k,v in (("B",before),("J",after))})
        change = w.transitions([case],["cf"])
        self.assertEqual(change["answers"],{"dd":1})
        self.assertEqual(change["terms"]["field"]["ties"],1)
        self.assertAlmostEqual(change["terms"]["prior"]["mean"],before["prior"]["a"])
        with self.assertRaises(ValueError):
            w.readout(r,50001,self.state,"ad",[])

    def test_unconnected_event_is_not_a_motor_signal(self):
        data = w.contribution({(0,3)},self.state.edges,"ad")
        self.assertEqual(data["sensor"]["n"],1)
        self.assertEqual(data["sensor"]["connected"],{"a":0,"d":0})
        self.assertEqual(data["margin"],0.)
        for t,mapping in ((0,"aa"),(11,"ad")):
            with self.assertRaises(ValueError):
                w.contribution({(t,3)},self.state.edges,mapping)

    def test_bad_evidence_or_motor_values_fail(self):
        for spike in ([301,1],[310,self.hidden+1],[311,self.hidden+1],[621,w.field.COPY]):
            r = self.trial()
            r["net"]["spikes"].append(spike)
            with self.assertRaises(ValueError):
                w.readout(r,1,self.state,"ad",[])
        for name,value in (("formed",1),("views",[[],[2],[]]),("choice",0),
                           ("start",2),("drive",[.04,.36])):
            r = self.trial()
            r["net"][name] = value
            with self.assertRaises(ValueError):
                w.readout(r,1,self.state,"ad",[])
        r = self.trial()
        r["net"]["drive"][0] += 1e-8
        with self.assertRaises(ValueError):
            w.readout(r,1,self.state,"ad",[])
