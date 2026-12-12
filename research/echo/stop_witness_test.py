"""E9f. Test the separation between a measured answer and a subsequent weight update."""
from unittest import TestCase

from . import field_audit, stop_witness as audit
from .command_audit import update


class WitnessTests(TestCase):
    def test_clock_and_layout(self):
        def row(lead):
            return dict(net=dict(start=101,spikes=[[101+lead,7],[111+lead,1156],[521+lead,1152]]))
        early = audit.impulses(row(1200),1200)
        self.assertEqual(early,audit.impulses(row(300),300))
        self.assertEqual(early,[(0,7),(10,1156)])
        self.assertEqual(audit.readout(early,{(7,0):.5,(1156,1):1.},"ad"),
                         audit.readout(early,{(7,1):.5,(1156,0):1.},"da"))
        with self.assertRaises(ValueError):
            audit.impulses(row(1200),300)
        with self.assertRaises(ValueError):
            audit.impulses(row(300),1200)

    def test_delayed_confirmation_and_later_update_are_distinct(self):
        old = field_audit.Plasticity()
        old.edges[7,1] = .5
        old.pending[7,1] = 1001,True
        state = audit.marker_compare.copy_state(old)
        state.edges[7,1] = update(update(.5,True),False)
        events = [dict(sent="d",cue=" x")]
        changes = audit.deposits([(0,7)],old,state,"ad",events,1)
        self.assertEqual([(c["key"],c["step"],c["count"]) for c in changes],[("d",1,1),("d",None,1)])
        self.assertGreater(changes[0]["delta"],0)
        self.assertLess(changes[1]["delta"],0)
        self.assertEqual(old.edges[7,1],.5)
        with self.assertRaises(ValueError):
            audit.deposits([(0,7)],old,state,"da",events,1)

    def test_no_success_assumed_for_budget_end(self):
        history = [dict(sent=None)]*48
        self.assertIsNone(audit.witness(None,dict(history=history),"ad"))
        totals = audit.report([dict(series=None)])["totals"]
        self.assertEqual(totals["witnesses"],0)
