"""E10. Count only new errors, verify control screens and pair by performed actions."""
import unittest

from . import revision_compare as compare
from .revision import probes


class RevisionComparison(unittest.TestCase):
    def test_blind_denominators(self):
        replies = {cue:("d" if len(cue.strip())==2 or cue=="d" else "a") for cue in probes(7811)}
        for key in (" ", "  ", "x"):
            replies[key] = None
        self.assertEqual(compare.assess(replies),
                         dict(replies=replies,silent=3,identity=2,trained=3,new=28))
        for bad in (dict(replies, a="other"),dict(replies, extra=None),dict(replies, **{" x":None,"x ":"x"})):
            with self.assertRaises(ValueError):
                compare.assess(bad)
        del replies[" "]
        with self.assertRaises(ValueError):
            compare.assess(replies)

    def test_require_a_new_reversal(self):
        before = dict(a="a",d="d")
        after = dict(a="d",d="a")
        self.assertEqual(compare.errors(before,after),["a","d"])
        self.assertEqual(compare.errors(dict(a="d",d=None),after),[])
        self.assertEqual(compare.errors(before,dict(a=None,d="d")),[])

    def test_relapse_and_late_return(self):
        tests = {str(s):dict(replies=dict(zip("ad",answers,strict=True)))
                 for s,answers in zip(compare.STEPS,("aa","ad","dd","ad"),strict=True)}
        result = compare.recovery("ad",tests)
        self.assertEqual(result["first"],dict(a=16,d=64))
        self.assertEqual(result["stable"],["d"])
        self.assertEqual(compare.recovery(["a"],tests)["hits"][64],["a"])
        for test in tests.values():
            test["replies"]["a"] = None
        self.assertEqual(compare.recovery(["a"],tests)["first"],dict(a=None))

    def test_shift_wraps_in_each_block_even_in_silence(self):
        visible = [dict(sent=c,shown=c) for c in ("a",None,"d")]
        control = [dict(sent=c,shown=None) for c in ("d",None,"d")]
        shifted = [dict(sent=c,shown=v) for c,v in zip("add",("d","a",None),strict=True)]
        for arm,rows in zip("VCY",(visible,control,shifted),strict=True):
            compare.check_delivery(arm,rows,visible)
        for arm,rows in (("V",control),("C",visible),("Y",visible),("Y",shifted[1:]),
                         ("Y",shifted[::-1]),("Z",shifted)):
            with self.assertRaises(ValueError):
                compare.check_delivery(arm,rows,visible)

    def test_identical_actions_through_each_probe(self):
        def case(affected,visible,control,differences):
            return dict(affected=affected,groups=dict(
                V=dict(hits={s:visible for s in compare.STEPS}),
                C=dict(hits={s:control for s in compare.STEPS},
                       probes={s:dict(different_actions=sum(i<=s for i in differences)) for s in compare.STEPS})))
        cases = [case("ad","ad","a",[17]),case("ad","","d",[]),case("d","a","a",[])]
        self.assertEqual(compare.paired(cases,"C",16,True),
                         dict(networks=3,eligible=5,both=1,visible_only=1,control_only=1,neither=2))
        self.assertEqual(compare.paired(cases,"C",64,True),
                         dict(networks=2,eligible=3,both=0,visible_only=0,control_only=1,neither=2))
        self.assertEqual(compare.paired(cases,"C",64),compare.paired(cases,"C",16,True))
