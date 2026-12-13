"""Synthetic controls for H232. No snapshots, guest or native observer required."""
from copy import deepcopy
import unittest

from . import successor_control as check


def window(copy=(), *, wired=True, effect=False, shared=False, quiet=False, held=False,
           spatial=False, winner=None):
    p = check.PORTS.index("p")
    fired = [p] if effect else []
    relay = [p] if shared or (wired and effect) else []
    inhibit = spatial or (wired and (quiet or held))
    ports = list(range(len(check.PORTS)))
    bins = []
    for t in range(check.TICKS):
        bins.append(dict(copy=[t == 0 and k in copy for k in check.PORTS],
                         motor=[int(t == 3 and k == winner) for k in check.PORTS],
                         relay=[int(j in relay and 1 <= t <= 8) for j in ports],
                         inhibition=int(inhibit), motor_arrivals=[0 for _ in ports],
                         visual=[], visual_arrivals=[], planes=[], core=[], traffic=[], signature=9,
                         ever=0, fan=[], integrated=0, increase=0, decrease=0, movement=0, us=1))
    return dict(start=1, end=2, neurons=0, synapses=0, visual_trace=[], trace={}, bins=bins,
                keys=[winner] if winner else [], motor=bins[3]["motor"],
                prediction=dict(optical=[], fired=[p] if shared else [], relay=relay),
                local=dict(fired=[]), quiet=dict(fired=[spatial, False], connected=inhibit),
                successor=dict(quiet=quiet, held=held, fired=fired))


def row(slot, net, copy=()):
    return dict(i=slot, slot=slot, executed=list(copy), task=0, net=net, sensor=str(slot),
                role="own" if slot else "preview", sent=net["keys"] if slot else [])


class SuccessorControlTest(unittest.TestCase):
    def test_exact_comparison_only_ignores_elapsed_time_and_new_report(self):
        current = window()
        old = deepcopy(current)
        old.pop("successor")
        old["bins"][2]["us"] += 99
        check.original(current, old)
        old["bins"][2]["signature"] += 1
        with self.assertRaises(ValueError):
            check.original(current, old)

    def test_redundant_excitatory_and_inhibitory_predictions(self):
        for kwargs in (dict(effect=True, shared=True), dict(quiet=True, spatial=True),
                       dict(held=True, spatial=True)):
            r = check.compare(window(**kwargs), window(wired=False, **kwargs), [])
            self.assertFalse(r["drive"])
        held = check.compare(window(held=True), window(wired=False, held=True), [])
        self.assertEqual(held["inhibition"], [True, False])
        self.assertTrue(held["drive"])

    def test_no_copy_of_preview_and_no_child_after_changed_choice(self):
        preview = window(winner="p")
        first = window(winner="p", effect=True)
        second = window(["p"], winner="d")
        batch = [row(0, preview), row(1, first), row(2, second, ["p"]), None]
        controls = [preview, window(wired=False, effect=True, winner="p"),
                    window(["p"], wired=False, winner="p")]
        calls = []
        def replay(sensor, previous):
            calls.append((sensor, previous))
            return controls[int(sensor)]
        result = check.prefix(batch, replay)
        self.assertEqual(calls, [("0", []), ("1", []), ("2", ["p"])])
        self.assertEqual((result["first_drive"],result["first_spike"],result["first_choice"]),
                         (1, [2,3], 2))
        self.assertEqual(result["events"][-1]["alternative"], ["p"])

    def test_changed_motor_input_is_rejected(self):
        altered = window()
        altered["bins"][3]["motor_arrivals"][0] += 1
        with self.assertRaises(ValueError):
            check.compare(window(), altered, [])
        altered = window()
        altered["bins"][0]["inhibition"] = 1
        with self.assertRaises(ValueError):
            check.compare(window(), altered, [])

    def test_no_choice_without_drive_change(self):
        batch = [row(0, window()), row(1, window(winner="p"))]
        with self.assertRaises(ValueError):
            check.prefix(batch, lambda sensor, previous: window())
        batch[1]["executed"] = ["p"]
        with self.assertRaises(ValueError):
            check.prefix(batch, lambda sensor, previous: window(winner="p" if sensor=="1" else None))


if __name__ == "__main__":
    unittest.main()
