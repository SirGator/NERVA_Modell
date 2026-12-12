"""E10 onset. Cover empty recoveries, relapses, exact order and matched exposure counts."""
from unittest import TestCase

from . import revision_onset as analysis


def trial(choice,action="a",image="a"):
    return dict(a=dict(sent=choice),sent=action,shown=image)


class OnsetTests(TestCase):
    def test_inclusive_effects_distinguish_own_choice_from_shown_character(self):
        rows = [trial("d","d","a"),trial("a"),trial("d","a",None),trial("a"),trial("a")]
        times = analysis.onset(rows,"a")
        self.assertEqual((times["first"],times["lasting"],times["correct"]),(2,4,3))
        self.assertEqual(times["at_first"],dict(actions=1,visible=2,matched=1))
        self.assertEqual(times["at_lasting"],dict(actions=3,visible=3,matched=2))
        self.assertEqual(times["through_end"],dict(actions=4,visible=4,matched=3))

    def test_missing_first_or_last_is_not_a_zero_step(self):
        never = analysis.onset([trial("d"),trial(None)],"a")
        self.assertIsNone(never["first"])
        self.assertIsNone(never["at_first"])
        lost = analysis.onset([trial("a"),trial("d")],"a")
        self.assertEqual(lost["first"],1)
        self.assertIsNone(lost["lasting"])
        self.assertIsNone(lost["at_lasting"])
        self.assertEqual(analysis.onset([trial("d"),trial("a")],"a")["lasting"],2)
        self.assertEqual(analysis.onset([trial("a")],"a")["lasting"],1)

    def test_previous_free_carry_only_reaches_first_frozen_window(self):
        state = analysis.field.Plasticity()
        state.end = analysis.WINDOW
        carry = [(0,state.end-7560,.1)]
        initial = analysis.readout(state,[],0,"ad",carry)
        self.assertGreater(initial["drive"][0],0.)
        self.assertIsNone(initial["sent"])
        self.assertEqual(analysis.readout(state,[],1,"ad",carry)["drive"],[0.,0.])
        with self.assertRaisesRegex(ValueError,"stale"):
            analysis.readout(state,[],0,"ad",[(0,0,.1)])

    def test_direction_uses_table_and_keeps_saved_projection_intact(self):
        state = analysis.field.Plasticity()
        state.end = analysis.WINDOW
        state.edges = {(1,0):1.,(2,1):.01}
        early = [(0,1),(10,2)]
        direct = analysis.readout(state,early,2,"ad",[])
        reverse = analysis.readout(state,early,2,"da",[])
        self.assertEqual(direct["drive"],reverse["drive"])
        self.assertEqual((direct["sent"],reverse["sent"]),("a","d"))
        self.assertEqual(state.edges,{(1,0):1.,(2,1):.01})
        self.assertEqual(state.end,analysis.WINDOW)
