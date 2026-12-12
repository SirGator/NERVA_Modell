"""E14 follow-up. Exercise trajectories and the timing boundary of a shortened blind test."""
import unittest

from . import span_audit as audit, span_onset as onset


class SpanOnsetTests(unittest.TestCase):
    def test_blind_exercises(self):
        for seed in (7811,7813):
            view = onset.exercises(seed)
            self.assertCountEqual(view,audit.TRAIN)
            records = [dict(cue=cue,sent="a") for cue in view]
            self.assertEqual(onset.score(records,view),dict.fromkeys(audit.TRAIN,"a"))
            with self.assertRaises(ValueError):
                onset.score(records[::-1],view)

    def test_changes_may_be_temporary(self):
        replies = [dict.fromkeys(audit.TRAIN,"a") for _ in range(25)]
        history = [dict(cue=cue,sent="a",example=None) for cue in audit.TRAIN*2]
        cue = audit.TRAIN[1]
        for j in (2,3,14,24):
            replies[j][cue] = "d"
        history[1].update(example="d",sent="d")
        out = onset.path_metrics(replies,history)
        self.assertEqual(out["cues"][cue],dict(start=False,end=True,changes=[2,4,14,15,24],last_recovery=24))
        self.assertTrue(out["steps"][1]["own_gain"])
        self.assertFalse(out["steps"][3]["own_loss"])
        history[0]["sent"] = "d"
        with self.assertRaises(ValueError):
            onset.path_metrics(replies,history)

    def test_absolute_clock_changes_only(self):
        def probe(start,lag=300):
            return dict(cue="gl ",sent="d",net=dict(start=start,drive=[1.,2.],spikes=[[start+lag,20]]))
        onset.matches([probe(90001)],[probe(1)])
        with self.assertRaises(ValueError):
            onset.matches([probe(90001)],[probe(1,600)])
        with self.assertRaises(ValueError):
            onset.matches([probe(90001)],[dict(probe(1),sent="a")])
