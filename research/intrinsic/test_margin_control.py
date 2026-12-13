"""H270. Identity, grouping, paired histories and distinctions between proposal and choice."""
from copy import deepcopy
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from . import margin_control as check
from .test_context_control import window


def record(pair=("Brinaxy","Ymint"),task=44,trial=0,decision="x"):
    image = dict(sent=[],matches=[],proposed=[],quiet=False,relay=[],inhibition=False,times={})
    hit = dict(unit=8,offsets=[[0],[10],[0],[0]])
    response = dict(image,sent=[decision],matches=[hit],proposed=[decision],relay=[decision],
                    times={decision:[3]})
    paths = {k:[deepcopy(v) for v in [image]*9+[response,image]] for k in check.PROGRAMS}
    expected = pair[1][0].lower() if task==43 else pair[0][-1]
    result = dict(windows=11,first={"positions":None,"choice":None})
    return dict(trial=trial,pair=pair,task=task,expected=expected,paths=paths,
                sensors=[str(i) for i in range(11)],comparisons={"uniform_joined":result})


def state(counters, cell=0, extra=False, trailer=b"checksum"):
    d = dict(binding=dict(units=[]))
    if counters is not None:
        d["binding"]["margins"] = counters
    if extra:
        d["motor"] = True
    payload = check.journal.compact(d).encode()
    raw = b"NV203P01"+len(payload).to_bytes(4,"little")+payload+bytes([cell])*44+trailer
    return SimpleNamespace(open=lambda _:BytesIO(raw),stat=lambda:SimpleNamespace(st_size=len(raw)))


class MarginTest(unittest.TestCase):
    def test_capacity_checks_all_observers(self):
        g = 2**30
        results = [MemoryError(),dict(reserve=g,available=8*g),dict(reserve=g,available=9*g)]
        with patch.object(check,"budget",side_effect=results),patch.object(check.time,"sleep") as pause:
            check.capacity(None,{},0)
            self.assertEqual(pause.call_count,2)
        with patch.object(check,"budget",return_value=dict(reserve=3*g,available=60*g)):
            with self.assertRaises(ValueError):
                check.capacity(None,{},0)

    def test_design_and_reversed_pairs(self):
        self.assertEqual(check.design("H268"),check.design("H262"))
        self.assertEqual([len(check.design(tag)) for tag in check.REFERENCES],[12,16,16,16])
        design = check.design("H269")
        self.assertEqual([j for j,(_,q,_,_) in enumerate(design) if q==44],[1,2,4,7,9,10,12,15])
        trials = [record(pair,q,i) for i,(pair,q,_,_) in enumerate(design)]
        result = check.swaps("H269",trials)
        self.assertEqual([r["distance"] for r in result],[1,1,1,1,1,1,2,2])
        self.assertEqual([r["targets"] for r in result if r["task"]==44],[["y","x"]]*4)

    @patch.object(check,"N",1)
    def test_only_calibration_metadata_and_trailer_change(self):
        old = check.common_state(state(None),False)
        self.assertEqual(old,check.common_state(state(check.COUNTERS,trailer=b"digest01"),True))
        self.assertNotEqual(old,check.common_state(state(check.COUNTERS,cell=1),True))
        self.assertNotEqual(old,check.common_state(state(check.COUNTERS,extra=True),True))
        with self.assertRaises(ValueError):
            check.common_state(state(check.COUNTERS[:-1]),True)
        with self.assertRaises(ValueError):
            check.common_state(state(check.COUNTERS,trailer=b""),True)

    def test_uniform_retains_every_tick_except_elapsed_time(self):
        old = window("joined",offer=True,winner="x")
        other = deepcopy(old)
        other["displacement"]["margins"] = [[2,2]]*4
        other["bins"][0]["us"] += 5
        check.invariant([old],[other])
        other["bins"][10]["motor_arrivals"][8] += 1
        with self.assertRaises(ValueError):
            check.invariant([old],[other])
        with self.assertRaises(ValueError):
            check.invariant([old],[])

    def test_larger_support_can_only_remove_offsets(self):
        base = [dict(unit=3,offsets=[[0],[10,20],[0],[0]])]
        subset = [dict(unit=3,offsets=[[0],[20],[0],[0]])]
        check.restrict(base,subset)
        check.restrict(base,[])
        with self.assertRaises(ValueError):
            check.restrict(subset,base)
        with self.assertRaises(ValueError):
            check.restrict([],base)

    def test_changed_location_can_leave_the_relay_unchanged(self):
        base = window("joined",offer=True,winner="x")
        new = deepcopy(base)
        base["displacement"]["matches"][0]["offsets"][1] = [10,20]
        new["displacement"]["matches"][0]["offsets"][1] = [20]
        def describe(net):
            side,_ = check.CONTROL.routed(net,[])
            return dict(side,matches=net["displacement"]["matches"],sent=net["keys"])
        result = check.intervention([base],[new],[describe(base)],[describe(new)])
        self.assertEqual(result["first"]["positions"],0)
        self.assertTrue(all(v is None for k,v in result["first"].items() if k!="positions"))

    def test_pairing_stops_at_divergence_and_checks_impulses(self):
        original = record()
        original["paths"]["joined"][9]["sent"] = ["y"]
        repeat = deepcopy(original)
        repeat["paths"]["joined"][10]["sent"] = ["a"]
        self.assertEqual(check.paired([original],[repeat]),[dict(trial=0,windows=10,stop="choice")])
        repeat["paths"]["uniform"][9]["times"]["x"] = [4]
        with self.assertRaises(ValueError):
            check.paired([original],[repeat])
        repeat["sensors"][8] = "different"
        self.assertEqual(check.paired([original],[repeat])[0]["stop"],"sensor")

    def test_count_only_reached_correct_followups(self):
        same = record(decision="y")
        same["paths"]["uniform"][9]["proposed"] = ["x","y"]
        wrong = record()
        divergent = record()
        divergent["paths"]["joined"][9]["sent"] = ["y"]
        result = divergent["comparisons"]["uniform_joined"]
        result["windows"],result["first"]["choice"] = 10,9
        score = check.summaries([same,wrong,divergent])
        self.assertEqual((score["questions"],score["followup"],score["common"]),(3,1,32))
        self.assertEqual(score["uniform"]["only_target"],0)
        self.assertEqual(score["uniform"]["correct"],1)
        self.assertEqual(score["joined"]["correct"],2)


if __name__=="__main__":
    unittest.main()
