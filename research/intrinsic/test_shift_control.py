"""H256. Small synthetic histories without native processes or research recordings."""
from copy import deepcopy
import unittest

from . import shift_control as control
from .test_successor_control import row, window


def net(*, shifted=False, proposal=None, quiet=False, winner=None, previous=(), shared=False):
    base = window(copy=previous, winner=winner)
    fired = [] if proposal is None else [control.PORTS.index(proposal)]
    hit = int(quiet or bool(fired))
    base["binding"] = dict(connected=True, learn=False, changes=0, fired=fired,
                           quiet=quiet, hits=hit, units=16)
    if shifted:
        matches = [dict(unit=0, offsets=[[22], [0], [0]])] if hit else []
        base["displacement"] = dict(gap=128, radius=64, groups=[3240, 409, 27], matches=matches)
    base["source"] = dict(connected=True, prediction=dict(fired=[]), quiet=dict(connected=False))
    base["successor"]["changes"] = 0
    if shared:
        base["prediction"]["fired"] = [control.PORTS.index("p")]
    relay = sorted(set(fired+base["prediction"]["fired"]))
    base["prediction"]["relay"] = relay
    base["quiet"]["connected"] = quiet
    for t, tick in enumerate(base["bins"]):
        tick["relay"] = [int(i in relay and 1 <= t <= 8) for i in range(len(control.PORTS))]
        tick["inhibition"] = int(quiet)
    return base


class ShiftTest(unittest.TestCase):
    def test_schedule_crosses_all_four_cases_at_each_indent(self):
        plan = control.design("H255")
        self.assertEqual(len(plan), 16)
        for n in range(4):
            self.assertEqual({(p,c) for p,q,c,s in plan if s == n}, set(control.BLOCK))
        self.assertEqual([q for p,q,c,s in plan[:4]], [43, 46, 48, 49])
        self.assertEqual([q for p,q,c,s in plan[-4:]], [49, 44, 46, 47])

    def test_redundant_proposal_does_not_change_drive(self):
        a, b = net(shared=True), net(shared=True, shifted=True, proposal="p")
        b["bins"][0]["us"] += 5
        result = control.prefix([row(0, a)], lambda *_: b, shifted_guest=False)
        self.assertEqual(result["first"]["proposal"], 0)
        self.assertIsNone(result["first"]["drive"])
        self.assertFalse(result["events"][0]["same_measurements"])

    def test_no_copy_of_blocked_key_and_stop_before_unmatched_image(self):
        a = net(winner="p")
        b = net(shifted=True, winner="d", proposal="d")
        calls = []
        def replay(image, previous):
            calls.append((image, previous))
            return b
        trial = control.prefix([row(0,a), row(1,a), None], replay, shifted_guest=False)
        self.assertEqual(calls, [("0", []), ("1", [])])
        self.assertEqual([trial["first"][k] for k in ("drive","spikes","decoder","choice")], [0,0,0,1])
        self.assertEqual(trial["first_motor_tick"], 3)
        self.assertEqual(trial["events"][1]["alternative"], ["d"])

    def test_reversed_observer_and_changed_spike_without_changed_key(self):
        a, b = net(winner="p", shifted=True, quiet=True), net(winner="p")
        a["bins"][4]["motor"][0] = 1
        a["motor"] = [a["motor"][0]+1, *a["motor"][1:]]
        trial = control.prefix([row(0,a)], lambda *_: b, shifted_guest=True)
        self.assertEqual(trial["first"]["inhibition"], 0)
        self.assertIsNone(trial["first"]["relay"])
        self.assertIsNone(trial["first"]["decoder"])
        self.assertEqual(trial["first_motor_tick"], 4)

    def test_timing_excluded_but_all_upstream_values_checked(self):
        a, b = net(), net(shifted=True)
        b["bins"][6]["us"] += 2
        trial = control.prefix([row(0,a)], lambda *_: b, shifted_guest=False)
        self.assertTrue(trial["events"][0]["same_measurements"])
        for proposal in (None, "d"):
            b = net(shifted=True, proposal=proposal)
            b["bins"][3]["signature"] += 1
            with self.assertRaises(ValueError):
                control.prefix([row(0,a)], lambda *_: b, shifted_guest=False)

    def test_reject_bad_routing_copy_and_offsets(self):
        a = net()
        b = net(shifted=True, proposal="x")
        with self.assertRaises(ValueError):
            control.prefix([row(0,a,["d"])], lambda *_: b, shifted_guest=False)
        invalid = deepcopy(b)
        invalid["bins"][2]["relay"] = [0]*len(control.PORTS)
        with self.assertRaises(ValueError):
            control.prefix([row(0,a)], lambda *_: invalid, shifted_guest=False)
        b["displacement"]["matches"][0]["offsets"][1] = [65]
        with self.assertRaises(ValueError):
            control.prefix([row(0,a)], lambda *_: b, shifted_guest=False)

    def test_earlier_change_does_not_reduce_pause_denominator(self):
        a, b = net(), net(shifted=True, proposal="x", winner="x")
        trial = control.prefix([row(j,a) for j in range(17)],
                              lambda k,_: b if k == "9" else net(shifted=True), shifted_guest=False)
        summary = control.quiet_check([dict(trial, both=True), dict(trial, both=False)])
        self.assertEqual((summary["planned"], summary["reached"], summary["silent"]), (7,0,0))


if __name__ == "__main__":
    unittest.main()
