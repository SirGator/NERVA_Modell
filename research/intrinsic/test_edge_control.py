"""Synthetic tests for the H258 motor and placement checks."""
from copy import deepcopy
import unittest

from . import edge_control as edge
from .test_shift_control import net, row


def effect(key, shifts):
    return dict(unit=key, offsets=[[0], shifts, [0]])


def competing():
    observed = net(shifted=True, proposal="x", quiet=True, winner="x", previous=["x"])
    observed["binding"]["hits"] = 2
    observed["displacement"]["matches"] = [effect(0,[10]), effect(1,[0])]
    fixed = net(quiet=True, previous=["x"])
    return observed, fixed


class EdgeTest(unittest.TestCase):
    def test_only_confirmed_contacts_contribute(self):
        def unit(*weights):
            return dict(weights=list(weights)+[0]*(len(edge.OUTPUTS)-len(weights)))
        binding = dict(units=[unit(1,2),unit(2,2)])
        self.assertEqual(edge.contacts(binding), [["d"], ["a","d"]])
        binding["units"][0]["weights"][0] = 3
        with self.assertRaises(ValueError):
            edge.contacts(binding)

    def test_zero_allowed_in_every_group(self):
        event = dict(offsets=[effect(0,[0,10]), effect(1,[0])],
                     recorded=dict(proposed=["x"], quiet=True, hits=2),
                     replay=dict(proposed=["x"], quiet=True, hits=2))
        outputs = [["x"],["quiet"]]
        self.assertTrue(all(u["fixed"] for u in edge.proposals(event,outputs)))
        event["offsets"][0]["offsets"][0] = [1]
        with self.assertRaises(ValueError):
            edge.proposals(event,outputs)
        event["replay"].update(proposed=[], hits=1)
        self.assertFalse(edge.proposals(event,outputs)[0]["fixed"])
        with self.assertRaises(ValueError):
            edge.proposals(event,[["y"],["quiet"]])

    def test_competing_impulse_and_stop_before_next_image(self):
        # The tenth window follows a common own x. The preview has no outgoing key.
        observed, fixed = competing()
        x = edge.PORTS.index("x")
        for value in (observed,fixed):
            value["bins"][3]["motor_arrivals"][x] = 27
        batch = [row(j,net(shifted=True,winner="x" if j==9 else None)) for j in range(10)]
        batch.extend((row(10,observed,["x"]),None))
        calls = []
        def read(sensor, pending):
            calls.append((sensor,pending))
            return fixed if sensor == "10" else net(winner="x" if sensor == "9" else None)
        trial = edge.replay(batch,read,[["x"],["quiet"]])
        self.assertEqual((len(calls),calls[-1]),(11,("10",["x"])))
        self.assertEqual(trial["first"]["choice"],10)
        self.assertIsNone(trial["first"]["inhibition"])
        sample = trial["events"][10]
        self.assertEqual(sample["motor"]["changed_ports"],["x"])
        a,b = (sample["motor"][k]["channels"]["x"] for k in ("recorded","replay"))
        self.assertEqual((a["relay"],a["arrivals"],a["spikes"]),(list(range(1,9)),27,[3]))
        self.assertEqual((b["relay"],b["arrivals"],b["spikes"]),([],27,[]))
        stats = edge.summary([trial,dict(windows=10,events=trial["events"][:10])])
        self.assertEqual(stats,dict(reached=1,competing=1,reached_but_no_conflict=0,
                                    both_inhibited=1,changed_at_ten=1,key_to_pause=1,repeated=1))

    def test_changed_arrival_or_inhibition_tick_rejected(self):
        observed, fixed = competing()
        record = row(10,observed,["x"])
        changed = deepcopy(fixed)
        changed["bins"][4]["motor_arrivals"][2] += 1
        with self.assertRaises(ValueError):
            edge.roots(record,changed,True)
        changed = deepcopy(fixed)
        changed["bins"][17]["inhibition"] = 0
        with self.assertRaises(ValueError):
            edge.roots(record,changed,True)

    def test_same_proposal_with_extra_placement_is_not_a_second_signal(self):
        event = dict(offsets=[effect(0,[0]), effect(1,[10])],
                     recorded=dict(proposed=["x"], quiet=False, hits=2),
                     replay=dict(proposed=["x"], quiet=False, hits=1))
        units = edge.proposals(event,[["x"],["x"]])
        self.assertEqual([u["fixed"] for u in units], [True,False])
        event["offsets"][1]["unit"] = 0
        with self.assertRaises(ValueError):
            edge.proposals(event,[["x"],["x"]])


if __name__ == "__main__":
    unittest.main()
