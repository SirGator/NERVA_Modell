"""E14a. Lock the early stopping points and retain paired scores by seed."""
import unittest

from . import span, span_peak as peak, span_score


class PeakTests(unittest.TestCase):
    def test_equal_early_exposure_except_demonstrations(self):
        for arm in "HD":
            rows = []
            def reply(i,cue,example,feedback):
                rows.append(dict(arm=arm,phase="lesson",cue=cue,example=example,sent="a"))
                return "a"
            span.practice(arm,24,reply)
            for n in (5,6):
                selected = peak.exercises(rows,arm,n)
                self.assertEqual([r["cue"] for r in selected],list(span.TRAIN[:n]))
                self.assertEqual(sum(r["example"] is not None for r in selected),n if arm=="D" else 0)
            for n in (4,7,5.):
                with self.assertRaises(ValueError):
                    peak.exercises(rows,arm,n)

    def test_change_direction_and_duplicate_guard(self):
        good = span_score.scores({cue:span.expected(cue) for cue in span.DISPLAYS})
        simple = span_score.scores(dict.fromkeys(span.DISPLAYS,"a"))
        cases = [dict(seed=s,arm=a,n=n,tests={"0":good if n==5 else simple,"60":simple},totals={})
                 for s in (7811,7813) for a in "DH" for n in (5,6)]
        report = peak.summarize(cases)
        self.assertEqual(report["paired"]["0"]["D5_to_D6"]["net"],-48)
        self.assertEqual(report["paired"]["60"]["D5_to_D6"]["net"],0)
        with self.assertRaises(ValueError):
            peak.summarize(cases[1:]+cases[-1:])
