"""Synthetic histories for H263. No guest or model required."""
from copy import deepcopy
import unittest

from . import context_control as check
from .test_shift_control import net, row


def window(name, *, offer=False, winner=None):
    value = net(shifted=True,proposal="x" if offer else None,winner=winner)
    d = value["displacement"]
    if name != "three":
        width = 0 if name == "bare" else 2
        d.update(gap=32,groups=check.GROUPS,context=width,
                 expanded=[6420,92,456,79] if width else check.GROUPS)
        if offer:
            d["matches"][0]["offsets"].append([0])
    return value


class ContextTest(unittest.TestCase):
    def test_planned_lengths_and_order(self):
        self.assertEqual([len(check.design(tag)) for tag in check.REFERENCE],[16,12,12,16])
        self.assertEqual(check.design("H261"),check.design("H257"))
        cases = check.design("H262")
        self.assertEqual([q for p,q,c,s in cases[::2]],[43,44,44,43,43,44,44,43])
        self.assertEqual([len(p[0]) for p,q,c,s in cases[::2]], [4,4,7,7,7,7,7,7])

    def test_one_common_offset_and_stricter_neighbour_rule(self):
        a = dict(unit=0,offsets=[[0],[0],[0]])
        b = dict(unit=0,offsets=[[0],[0,10],[-5,0],[0]])
        c = dict(unit=1,offsets=[[0],[0],[10],[0]])
        check.geometry([a],[b,c],[c])
        with self.assertRaises(ValueError):
            check.geometry([a],[c],[c])
        with self.assertRaises(ValueError):
            check.geometry([], [b,c], [c])
        with self.assertRaises(ValueError):
            check.geometry([a],[b,c],[dict(c,offsets=[[0],[0],[-10],[0]])])

    def test_weights_and_neighbour_count(self):
        value = window("joined",offer=True)
        self.assertEqual(len(check.candidates("joined",value,[["x"]])),1)
        with self.assertRaises(ValueError):
            check.candidates("joined",value,[["y"]])
        value["displacement"]["expanded"][2] -= 1
        with self.assertRaises(ValueError):
            check.candidates("joined",value,[["x"]])

    def test_preview_has_no_copy_and_stops_before_alien_image(self):
        proposed = window("bare",offer=True,winner="x")
        seen = []
        def query(sensor,copy):
            seen.append((sensor,copy))
            return proposed
        rows = [row(i,window("three")) for i in range(2)]+[None]
        trace = check.collect(rows,query,False)
        self.assertEqual(len(trace),2)
        self.assertEqual(seen,[("0",[]),("1",[])])
        with self.assertRaises(ValueError):
            check.collect(rows,query,True)

    def test_reference_checks_every_tick_and_endpoint(self):
        a = window("three")
        rows = [row(i,a) for i in range(17)]
        b = deepcopy(a)
        b["bins"][7]["us"] += 8
        self.assertEqual(len(check.collect(rows,lambda *_: b,True)),17)
        b["bins"][7]["motor"][1] = 1
        with self.assertRaises(ValueError):
            check.collect(rows,lambda *_: b,True)
        with self.assertRaises(ValueError):
            check.trial_result({},rows,{"three":([a]*17,"wrong",1)},"three","expected",[["x"]])

    def test_shorter_comparison_retains_only_common_opportunities(self):
        paths = {k:[window(k) for _ in range(17)] for k in check.PROGRAMS}
        for name in paths:
            paths[name][9] = window(name,offer=True,winner="x")
        paths["bare"][10] = window("bare",offer=True,winner="x")
        for group in paths.values():
            group[10]["bins"][0]["copy"][check.PORTS.index("x")] = True
        paths["bare"] = paths["bare"][:11]
        rows = [row(i,v,["x"] if i==10 else []) for i,v in enumerate(paths["three"])]
        label = dict(trial=0,pair=["Brinxx","Ymint"],task=44,canonical=40,spaces=0,expected="x",both=True)
        runs = {k:(v,k,1) for k,v in paths.items()}
        # An independently moving prompt admits a displaced extra key only in bare.
        paths["bare"][10]["displacement"]["matches"][0]["offsets"][2] = [10]
        trial = check.trial_result(label,rows,runs,"three","three",[["x"]])
        self.assertEqual(trial["comparisons"]["bare_joined"]["first"]["choice"],10)
        self.assertEqual(trial["comparisons"]["three_joined"]["windows"],17)
        summary = check.summaries([trial])["bare_joined"]
        self.assertEqual((summary["followup"],summary["bare"]["extra"],summary["joined"]["extra"]),
                         (1,1,0))

    def test_swap_distinguishes_matching_units_from_their_positions(self):
        trials = []
        for j,(pair,q,c,s) in enumerate(check.design("H262")):
            trace = [dict(sent=[]) for _ in range(9)]
            trace.append(dict(matches=[dict(unit=0,offsets=[[10 if pair[0].endswith("x") else 20]])],
                              proposed=["x"],quiet=False,relay=["x"],inhibition=False,times={},sent=["x"]))
            trials.append(dict(pair=pair,trial=j,task=q,expected=pair[0][-1] if q==44 else pair[1][0].lower(),
                               paths={k:trace for k in check.PROGRAMS},sensors=["same"]))
        pairs = check.swaps(trials)
        self.assertEqual(len(pairs),4)
        for pair in pairs:
            result = pair["observers"]["joined"]
            self.assertTrue(result["units_equal"] and result["signals_equal"])
            self.assertFalse(result["offsets_equal"])


if __name__ == "__main__":
    unittest.main()
