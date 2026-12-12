"""E14a. Hold out the two guest runs and preserve the comparison direction."""
import unittest

from . import span, span_recheck, span_score


class RecheckTests(unittest.TestCase):
    def test_guest_runs_are_separate(self):
        pairs = span_recheck.pairs()
        self.assertEqual(len(set(pairs)),11)
        self.assertNotIn(span.GUEST,pairs)
        self.assertCountEqual([*pairs,span.GUEST],span_score.PAIRS)

    def test_differences(self):
        full = span_score.scores({cue:span.expected(cue) for cue in span.DISPLAYS})
        simple = span_score.scores(dict.fromkeys(span.DISPLAYS,"d"))
        result = span_recheck.summary([{"tests":{"B":simple,"5":full,"6":simple}}])
        self.assertEqual(result["pairs"]["B_to_5"]["net"],24)
        self.assertEqual(result["pairs"]["5_to_6"]["net"],-24)
        self.assertEqual(result["pairs"]["5_to_6"]["losses"],12)
