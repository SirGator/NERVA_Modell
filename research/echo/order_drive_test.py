"""Small E8c examples with explicit arrivals, delayed credit and port reversal."""
import math
from unittest import TestCase

from . import order_drive as drive


def observed(i, port=0, lag=720, stage="mislead"):
    start = i*50_000+1
    spikes = [[start+300,5]]
    if port is not None:
        spikes.append([start+lag,drive.COPY+port])
    return dict(i=i,j=i,cue="xx",stage=stage,example="a" if stage=="mislead" else "d",
                sent=None if port is None else "ad"[port],
                net=dict(start=start,spikes=spikes,views=[[],[5],[5]],drive=[0.,0.]))


class DriveTests(TestCase):
    def test_intersection_fires_only_at_the_earlier_time(self):
        net = dict(start=1,views=[[],[2,5],[5,7]],spikes=[[301,2],[301,5],[601,7],[8001,5]])
        self.assertEqual(drive.split(net),dict(cue_only={2},shared={5},example_only={7}))
        for invalid in ([[601,5]],[[310,2]],[[610,7]]):
            with self.assertRaisesRegex(ValueError,"spike"):
                drive.split(dict(net,spikes=net["spikes"]+invalid))

    def test_same_spike_uses_the_old_weight_even_after_an_earlier_confirmation(self):
        ledger = drive.History()
        ledger.advance(observed(0))
        self.assertEqual(ledger.weights,{(5,0):0.})
        ledger.advance(observed(1))
        self.assertEqual(ledger.weights,{(5,0):0.})
        before = ledger.weights.copy()
        row = observed(2,port=1,stage="training")
        at_demo,changes = ledger.advance(row)
        measurement = drive.decompose(row,"ad",drive.split(row["net"]),before,at_demo)
        self.assertEqual(measurement["measured"]["a"],0.)
        gain = drive.update(0.,True)
        self.assertAlmostEqual(gain,.1478562)
        self.assertEqual(measurement["hypothetical_repeat"]["extra"]["a"],gain)
        self.assertEqual(changes,[((5,0),("mislead",1,"xx","a"),gain,2,310)])

    def test_action_at_the_exact_window_boundary_does_not_confirm(self):
        for lag,formed in ((300,False),(1099,True),(1100,False)):
            ledger = drive.History()
            ledger.advance(observed(0,lag=lag))
            self.assertEqual(bool(ledger.weights),formed)

    def test_order_of_physical_ports_and_rounding(self):
        row = observed(0,stage="training")
        groups = dict(cue_only={1},shared={2},example_only={3})
        before = {(1,1):1.,(2,1):.5,(2,0):.25,(3,0):1.}
        # Motor 0 corresponds to d in this guest. The example alone is not attenuated.
        row["net"]["drive"] = [drive.readout(.25,1.),drive.readout(1.5,0.)]
        result = drive.decompose(row,"da",groups,before,{(2,0):.1,(2,1):.7})
        parts = result["contributions"]
        self.assertEqual(parts["example_only"],drive.pair(0.,1.))
        self.assertEqual(parts["shared"]["d"],.25*math.exp(-1))
        self.assertEqual(result["measured"]["a"],row["net"]["drive"][1])
        self.assertEqual(result["hypothetical_repeat"]["extra"],drive.pair(.7,.1))
        for key in ("a","d","d_minus_a"):
            total = sum(v[key] for v in parts.values())+result["rounding"][key]
            self.assertAlmostEqual(total,result["measured"][key])
        before[1,1] = .8
        with self.assertRaisesRegex(ValueError,"potential mismatch"):
            drive.decompose(row,"da",groups,before,{})

    def test_origin_of_weight_changes_is_not_the_action_that_settles_them(self):
        groups = dict(cue_only={1},shared={2},example_only={3})
        def window(i,a,d):
            early,late = drive.pair(a,0.),drive.pair(0.,d)
            return dict(row=i,measured=drive.pair(a,d),rounding=drive.pair(0.,0.),
                        contributions=dict(cue_only=early,shared=drive.pair(0.,0.),example_only=late))
        first = window(25,0.,1.)
        second = window(27,drive.DECAY*.5,.9)
        changes = [((1,1),("mislead",55,"xx","a"),.5,25,310),
                   ((3,0),None,-.1,26,8010),((4,1),None,-.9,25,310)]
        c = drive.comparison(first,second,groups,changes,"da")
        self.assertEqual(c["by_previous_confirmation"]["mislead"]["a"],drive.DECAY*.5)
        self.assertEqual(c["by_previous_confirmation"]["unconfirmed"]["d"],-.1)
        self.assertEqual(c["details"][0]["confirmation"]["row"],55)
        self.assertEqual(c["details"][0]["update_row"],25)
        with self.assertRaisesRegex(ValueError,"incomplete attribution"):
            drive.comparison(first,second,groups,changes[1:],"da")
