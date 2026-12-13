"""E15. Fixed task weights, order contrasts and matched unaided controls."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from . import fork, fork_compare as check, fork_score


def score(fn):
    return fork_score.scores({cue:fn(cue) for cue in fork.DISPLAYS})


def scenario(single="a",pair="a"):
    baseline = score(lambda cue:"a")
    arms = {}
    for key in check.ARMS:
        tests = {t:baseline for t in (("0","60") if key in check.DELAY else ("0",))}
        arms[key] = dict(tests=tests,activity={},examples=0,actions=["a"])
    arms["a"]["actions"] = [single]
    arms["b"]["actions"] = [pair]
    arms["U"]["examples"] = int(single!="a")
    arms["V"]["examples"] = int(pair!="d")
    return dict(baseline=baseline,arms=arms)


class ForkComparison(unittest.TestCase):
    def test_scoring_fresh_only(self):
        for key in ("a","d",None):
            data = check.count(score(lambda cue:key))
            self.assertEqual((data["points"],data["both"]),(0 if key is None else 24,0))
        data = check.count(score(lambda cue:fork.expected(cue) if cue in fork.FRESH else None))
        self.assertEqual([data[k] for k in ("points","practice","identity","both","all_correct")],
                         [48,0,0,1,1])
        self.assertEqual(check.count(score(lambda cue:"d" if cue.count(" ")==1 else "a"))["points"],48)

    def test_every_fixed_pair_of_columns(self):
        from collections import Counter, defaultdict
        for i in range(3):
            values = defaultdict(Counter)
            for cue in fork.FRESH:
                values[cue[:i]+cue[i+1:]][fork.expected(cue)] += check.previous.weight(cue)
            self.assertEqual(sum(max(hits.values()) for hits in values.values()),32)

    def test_switch_counts_keep_distinct_images(self):
        one = score(lambda cue:"a")
        two = score(lambda cue:"a" if cue==" j " else "d")
        data = check.changes(one,two)
        self.assertEqual([data[k] for k in ("switches","gains","losses","net","wins")],[35,24,11,2,1])

    def test_factorial_signs_and_decomposition(self):
        data = check.contrasts(dict(A=32,B=26,AB=24,BA=31,Ab=25,bA=28,aB=26,Ba=29,ab=23,ba=25))
        self.assertEqual(data,dict(both=7,single=3,pair=3,neither=2,joint=3,first=-6,task=10,example=3))

    def test_aided_then_wrong_unassisted(self):
        case = scenario(pair=None)
        case["arms"]["V"]["actions"] = ["d"]
        data = check.intervention(case,"V")
        self.assertEqual([data[k] for k in ("errors","aided","corrected_0","retained")],[1,1,0,0])
        case["arms"]["V"]["tests"]["0"] = score(fork.expected)
        case["arms"]["bb"]["tests"]["60"] = score(fork.expected)
        data = check.intervention(case,"V")
        self.assertEqual([data[k] for k in ("helped_0","hurt_60","retained")],[1,1,0])

    def test_correct_first_attempt_and_bad_dose(self):
        case = scenario()
        case["arms"]["U"]["tests"]["60"] = score(lambda cue:None)
        with self.assertRaises(ValueError):
            check.intervention(case,"U")
        case["arms"]["aa"]["tests"]["60"] = case["arms"]["U"]["tests"]["60"]
        data = check.intervention(case,"U")
        self.assertEqual((data["errors"],data["lost_60"]),(0,1))
        case["arms"]["U"]["examples"] = 1
        with self.assertRaises(ValueError):
            check.intervention(case,"U")

    def test_report_rejects_duplicate_and_missing_networks(self):
        cases = [dict(seed=s,hidden=n,wiring=w,totals={"blind":1100},**scenario())
                 for s in (7811,7813) for n in check.previous.WIDTHS for w in (101,102,103)]
        data = check.report(cases,{})
        self.assertEqual(data["overall"]["groups"]["Z"]["0"]["points"],24*24)
        self.assertEqual(data["by_size"][4096]["feedback"]["V"]["errors"],6)
        self.assertEqual(data["by_guest"][7811]["networks"],12)
        for group in (cases[:-1],cases[:-1]+cases[:1],cases+cases[:1]):
            with self.assertRaises(ValueError):
                check.report(group,{})

    def test_reject_contaminated_probe_or_changed_reply(self):
        one = score(lambda cue:"a")
        rows = [dict(cue=cue,sent="a",net={}) for cue in fork.DISPLAYS]
        view = list(fork.DISPLAYS)
        verify = lambda:check.evaluate(Mock(),Mock(end=0),[],rows,view,one)
        self.assertEqual(verify(),one)
        rows[0]["example"] = None
        with self.assertRaises(ValueError):
            verify()
        rows[0].pop("example")
        rows[0]["sent"] = "d"
        with self.assertRaises(ValueError):
            verify()

    def test_shared_queue_invokes_e15_worker(self):
        with TemporaryDirectory() as work, ThreadPoolExecutor(1) as pool:
            folder = Path(work)
            (folder/"results.json").touch()
            with patch.object(check.previous,"verify",side_effect=AssertionError):
                self.assertEqual(check.previous.submit(pool,[("E15",folder)],0,worker=lambda t:t[0]),["E15"])
