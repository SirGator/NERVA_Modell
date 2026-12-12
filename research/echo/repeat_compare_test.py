"""E9e. Conditional outcomes use observable errors and compare the same original network."""
from unittest import TestCase

from . import repeat_compare as checks, repeat_audit


def probe(choices,score=16):
    return dict(replies=dict(zip(("x "," x","xx"),choices,strict=True)),new=score,hits=dict(previous=6,own=2))


def branch(before,after,late=None):
    tests = dict.fromkeys(checks.STEPS,after)
    if late:
        tests["128"] = late
    return dict(change=checks.change(before,tests),practice={"example":{"count":4}})


class RepetitionReport(TestCase):
    def test_recovered_last_probe_is_not_continuous_retention(self):
        change = branch(probe("ddd"),probe("aad"),probe("dad"))["change"]
        self.assertEqual(change["post"],3)
        self.assertEqual(change["direct"],[3,3,2,3])
        self.assertEqual(change["stable"],2)
        self.assertEqual(change["newly_stable"],[" x"])
        self.assertEqual(change["dropped"],["x "])

    def test_equal_totals_can_hide_a_reversal(self):
        change = branch(probe("add"),probe("dad"))["change"]
        self.assertEqual(change["pre"],change["post"])
        self.assertEqual(change["gained"],[" x"])
        self.assertEqual(change["lost"],["x "])

    def test_aggregate_uses_pairs_and_prior_success(self):
        a,b = probe("ddd",15),probe("aad",19)
        cases = []
        for before,p,r in ((a,b,a),(b,a,b),(b,b,b)):
            arms = dict.fromkeys(repeat_audit.ARMS,branch(before,p))
            arms["R"] = branch(before,r)
            cases.append(dict(arms=arms))
        summary = checks.summarize(cases)
        self.assertEqual(summary["paired"]["transfer"],dict(better=1,equal=1,worse=1,total=0))
        self.assertEqual(summary["arms"]["P"]["acquired"],1)
        self.assertEqual(summary["arms"]["P"]["lost"],1)

    def test_silence_and_truncation(self):
        replies = [dict(sent=None) for _ in range(48)]
        plan = repeat_audit.roles("P",replies)
        history = [{**r,**p} for r,p in zip(replies,plan,strict=True)]
        stats = checks.practice(plan,history)
        self.assertEqual(stats["example"],dict(count=28,right=0))
        self.assertTrue(all(v is None for v in stats["first_success"].values()))
        history[1]["cue"] = "xx"
        with self.assertRaises(ValueError):
            checks.practice(plan,history)
