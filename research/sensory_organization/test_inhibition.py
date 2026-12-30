from copy import deepcopy
from unittest import TestCase

from .audit_inhibition import assess as audit
from .audit_inhibition import verify_inputs
from .inhibition import assess
from .inhibition_confirmation import arms, designs
from .motor_return import probes

TIMES = (12000, 14000, 16000)
PORTS = [640, 641, 642, 643]
SENSORS = [set(range(916, 932)), set(range(932, 948))]


def complete():
    def trial(t=0, reverse=False):
        frame = {"before": [[640, 991]], "after": [[642, 3641]], "action": 0, "lamp": None}
        if t:
            frame["lamp"] = int(reverse)
            frame["after"].extend([i, t] for i in sorted(SENSORS[int(reverse)]))
            if reverse:
                frame["after"].append([643, t + 1500])
        return frame

    return [trial()] + [trial(t, r) for t in TIMES for r in (False, True)]


class Recovered(TestCase):
    def test_control_designs(self):
        self.assertEqual(len(designs()), 32)
        for x in designs().values():
            self.assertEqual(
                probes(x), ((None, False),) + tuple((t, r) for t in TIMES for r in (False, True))
            )
            self.assertEqual(x["response"]["refractory_us"], 1200)
        t = arms(1, 0)
        a = deepcopy(t["local"])
        a["response"]["inhibition"]["frozen"] = True
        self.assertEqual(a, t["frozen"])
        a["response"]["inhibition"]["keep_collateral"] = True
        self.assertEqual(a, t["feedback"])
        self.assertEqual(t["formed"]["response"], t["shuffle"]["response"])

    def test_all_seven_frozen_copies_required(self):
        def score(frames):
            result = assess(frames, [2, 3], 0, 0, TIMES)
            self.assertEqual(result, audit(frames, PORTS, SENSORS, 0, 0, 0, 0))
            return result["sequence"]

        self.assertTrue(score(complete()))
        for i in range(1, 7):
            frames = complete()
            if i % 2:
                frames[i]["after"].append([642, 20000])
            else:
                frames[i]["after"][-1][1] = TIMES[i // 2 - 1] + 2501
            self.assertFalse(score(frames))
        with self.assertRaises(ValueError):
            assess(complete()[:-1], [2, 3], 0, 0, TIMES)
        for changed in ([[642, 3642]], [[642, 3641], [916, 11000]]):
            frames = complete()
            frames[1]["after"][0:1] = changed
            with self.assertRaises(ValueError):
                audit(frames, PORTS, SENSORS, 0, 0, 0, 0)

    def test_frozen_and_learned_paths_have_distinct_latencies(self):
        frames = [{"before": [], "after": [[624, 3400], [916, 4000]]}]
        data = {"weights": [0.001] * 512, "targets": list(range(624, 640))}
        config = {"threshold": 0.9, "frozen": True}
        self.assertEqual(verify_inputs(frames, PORTS, data, config), 1)
        with self.assertRaises(ValueError):
            verify_inputs(frames, PORTS, data, config | {"keep_collateral": True})
        frames[0]["after"].insert(1, [948, 3600])
        verify_inputs(frames, PORTS, data, config | {"keep_collateral": True})
        data["weights"][0] = 1.0
        with self.assertRaises(ValueError):
            verify_inputs(frames, PORTS, data, config | {"keep_collateral": True})
        with self.assertRaises(ValueError):
            verify_inputs(frames, PORTS, data, {"threshold": 0.7})
        frames[0]["after"].pop(1)
        frames[0]["after"].append([948, 5300])
        verify_inputs(frames, PORTS, data, {"threshold": 0.7})
        with self.assertRaises(ValueError):
            verify_inputs(frames, PORTS, data, {"threshold": 0.7, "cross": True})
