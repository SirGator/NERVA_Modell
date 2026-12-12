"""E14. Balanced denominators, response switches and first visible errors."""
import unittest

from . import contrast_compare, span, span_audit, span_compare as check, span_score


def score(fn):
    return span_score.scores({cue:fn(cue) for cue in span.DISPLAYS})


class SpanComparison(unittest.TestCase):
    def test_denominators(self):
        for key in ("a","d",None):
            case = score(lambda cue:key)
            self.assertEqual(case,contrast_compare.assess(case["replies"],check.GROUPS))
            data = check.count(case)
            self.assertEqual(data["points"],0 if key is None else 24)
            self.assertEqual(data["both"],0)
            self.assertEqual(data["fresh_"+str(key)],36)
        data = check.count(score(span.expected))
        self.assertEqual([data[k] for k in ("points","same_test","mixed_test","both")],[48,24,24,1])
        self.assertEqual([data[k] for k in check.PLACES.values()],[4,4,4,8,8,8])

    def test_shortcuts(self):
        left = check.count(score(lambda cue:"a" if cue[0]==" " else "d"))
        self.assertEqual((left["both"],left["points"],left["above_single_column"]),(1,32,0))
        repeat = check.count(score(lambda cue:"d" if len(set(cue.replace(" ","")))==1
                                   and len(cue.replace(" ",""))==2 else "a"))
        self.assertEqual((repeat["points"],repeat["both"]),(36,0))
        mixed = check.count(score(lambda cue:"d" if len(set(cue.replace(" ","")))==2 else "a"))
        self.assertEqual((mixed["points"],mixed["both"]),(36,0))

    def test_balanced_change_and_mistake_to_silence(self):
        a,d,quiet = (score(lambda cue:key) for key in ("a","d",None))
        diff = check.changes(a,d)
        self.assertEqual((diff["switches"],diff["gains"],diff["losses"],diff["ties"]),(36,24,12,1))
        self.assertEqual((diff["gained_points"],diff["lost_points"]),(24,24))
        diff = check.changes(a,quiet)
        self.assertEqual((diff["switches"],diff["losses"],diff["defeats"],diff["net"]),(36,12,1,-24))

    def test_separate_assisted_second_attempt(self):
        history = []
        def answer(i,cue,example,feedback):
            history.append(dict(cue=cue,example=example,sent=example))
            return example
        span.practice("H",24,answer)
        self.assertEqual(span_audit.examples("H",history),12)
        tests = {"0":score(lambda cue:"a"),"60":score(lambda cue:"d")}
        out = check.correction("H",history,tests)
        self.assertEqual((out["errors"],out["recovered"],out["immediate"],out["later"]),(12,12,6,6))
        self.assertEqual((out["retained"],out["help_only"],out["lost"]),(0,6,0))

    def test_count_identity_and_timing_separately(self):
        def row(at,cell):
            return dict(sent="a",net=dict(spikes=[[at,cell]],drive=[1.,0.],formed=1,
                                          movement=0.,increase=0,decrease=0,removed=0))
        left = [row(301,2),row(311,1234)]
        right = [row(1,2),row(11,1235)]
        stats = check.neural_pair(left,right)
        self.assertEqual((stats["spikes"],stats["identity"],stats["choices"]),(2,1,0))
        self.assertEqual(check.activity(left)["field_spikes"],1)

    def test_wait_preserves_fixed_order_and_rejects_missing_reports(self):
        from concurrent.futures import ThreadPoolExecutor
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as work, ThreadPoolExecutor(2) as pool:
            folder = Path(work)
            paths = [folder/"b",folder/"a"]
            for path in paths:
                path.mkdir()
            tasks = [(None,p) for p in paths]
            with patch.object(check,"verify",lambda task:task[1].name):
                (paths[1]/"results.json").touch()
                with self.assertRaises(ValueError):
                    check.submit(pool,tasks,0)
                (paths[0]/"results.json").touch()
                self.assertEqual(check.submit(pool,tasks,0),["b","a"])
