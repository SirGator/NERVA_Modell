from copy import deepcopy
from unittest import TestCase

import numpy as np

from .audit_temporal import input_bits, panel
from .temporal import BITS, DEFAULTS, assess, build, choose, designs, mask, pack, trace
from .temporal_confirmation import comparison, singles
from .temporal_replay import amplitudes, crossing, prediction_crossings, replay, wiring
from .trials import targets
from .visual_limits import conditions, trials


class VisualSelection(TestCase):
    def test_equal_gate_voltage_fires_with_no_timestamps_from_other_trials(self):
        # 31331, second meaning, after 96 lessons, probe 157. A continuous
        # double-precision approximation falls just below the gate threshold.
        decay, _ = wiring(31331, 675, native=True)
        burst = amplitudes(0.87 / 32, decay[160:192, 201]).sum()
        self.assertEqual(burst, 0.7828888054937124)
        threshold = np.float32(1.0514285564422607)
        data = {
            5001: np.array([burst]),
            7301: np.array([0.3594612955857883]),
            7401: np.array([burst]),
        }
        self.assertTrue(crossing(data, threshold, 340)[7401].item())
        batch = {t: np.append(v, 0.0) for t, v in data.items()}
        batch[6201] = np.array([0.0, 1.2])
        np.testing.assert_array_equal(crossing(batch, threshold, 340)[7401], [True, False])
        self.assertFalse(crossing(data, np.nextafter(threshold, np.float32(2)), 340)[7401].item())

    def test_external_input_is_distinct_from_repeated_buffered_and_downstream_spikes(self):
        events = [(678, 1), (806, 551), (3, 601), (678, 2001), (806, 2951), (3, 3001), (931, 51)]
        raw = {"training": [], "tests": [{"spikes": events}], "cells": 937}
        t = pack(raw)["tests"][0]
        self.assertEqual(trace(t, 937, buffered=True)[1], {1: 8, 2001: 8})
        with self.assertRaises(ValueError):
            trace(t, 937)
        t["events"].append([4000, format(1 << 931, "x")])
        with self.assertRaises(ValueError):
            trace(t, 937, buffered=True)

    def test_inhibitory_relays_follow_repeated_primary_inputs_only(self):
        events = [(678, 1), (940, 21), (678, 301), (940, 321), (1577, 301)]
        raw = {"training": [], "tests": [{"spikes": events}], "cells": 1833}
        t = pack(raw)["tests"][0]
        self.assertEqual(
            trace(t, 1833, buffered=True, second=1577, inhibitory_copy=True)[1],
            {1: 8, 301: 8 | (1 << 128)},
        )
        with self.assertRaises(ValueError):
            trace(t, 1833, buffered=True, second=1577)
        t["events"][-1][0] += 1
        with self.assertRaises(ValueError):
            trace(t, 1833, buffered=True, second=1577, inhibitory_copy=True)

    def test_subthreshold_charge_survives_training_and_each_probe_is_a_fork(self):
        # A silent prediction cell retains a trace of the negative primer.
        # A cell that fired in the last lesson starts from the reset voltage.
        inputs = {
            7301: np.array([[-2.0, 0.6], [0.26393672, 0.26393672], [0.26393672, 0.26393672]]),
            9701: np.array([[0.35, 0.35], [0.35514853, 0.35514853], [0.35514853, 0.35514853]]),
            10901: np.array([[0.0], [0.3], [0.3]]),
        }
        charge = {}
        spikes = prediction_crossings(inputs, 0.5, 1, probe_charge=charge)
        delayed = {t: x[1:] for t, x in inputs.items()}
        for t, actual in prediction_crossings(delayed, 0.5, 0, initial=charge).items():
            np.testing.assert_array_equal(actual, spikes[t][1:])
        earlier = {7101: np.array([[0.5, 0.5]]), **delayed}
        early = prediction_crossings(earlier, 0.5, 0, initial=charge)
        np.testing.assert_array_equal(early[7101], [[False, True], [False, True]])
        np.testing.assert_array_equal(spikes[9701][1:], [[False, True], [False, True]])
        np.testing.assert_array_equal(spikes[10901][1:], [[True, False], [True, False]])
        isolated = prediction_crossings(inputs, 0.5, 0)
        self.assertTrue(isolated[9701][1:].all())

    def test_rounded_amplitudes_reach_threshold_exactly_on_the_last_image(self):
        # 30938, short integration, world 1, probe 438, prediction cell 646.
        inputs = {
            t: np.array([[v]])
            for t, v in [
                (7301, 0.336405034569907),
                (9701, 0.18890944952727295),
                (10901, 0.2232803566075745),
            ]
        }
        self.assertTrue(prediction_crossings(inputs, 0.5, 0)[10901].item())
        inputs[10901] -= 0.00000005
        self.assertFalse(prediction_crossings(inputs, 0.5, 0)[10901].item())

    def test_presentations_match_without_question_labels(self):
        for name in ("paired", "variable", "variable_low", "SN", "NS", "no_motor"):
            spec = designs()[name]
            a, b = (build(14, w, spec) for w in BITS)
            self.assertEqual(len(a["lessons"]), 96)
            self.assertEqual(a["probes"], b["probes"])
            for left, right in zip(a["lessons"], b["lessons"], strict=True):
                self.assertEqual(set(left), {"cue", "frames", "effect", "frozen"})
                self.assertEqual(len(left["frames"]), 1)
                self.assertEqual(left | {"effect": right["effect"]}, right)
                self.assertNotEqual(left["effect"] is None, right["effect"] is None)
            for x, (expected, _, _) in zip(a["probes"][:-1], panel(14, spec["vary"]), strict=True):
                self.assertEqual(set(x), {"cue", "frames"})
                t = {1: mask(x["cue"])}
                for f in x["frames"]:
                    t[1 + f["at"]] = mask(f["cue"])
                self.assertEqual(input_bits(t), expected)

    def test_routing_is_distinct_from_motor_answers(self):
        n = 47
        addresses = dict(zip("imcx", targets(n, 0), strict=True))
        probes = build(n, 0, designs()["paired"])["probes"]
        signals = [[], []]
        for (q, a, b), labels, query in panel(n, False):
            for w in BITS:
                slot = int(query == "g") ^ w
                y = (b if slot else a) << 480
                if labels and (letter := labels[slot]):
                    y |= 1 << (608 + addresses[letter] * 8)
                signals[w].append(y)
        totals = assess(n, signals, probes)
        self.assertEqual(totals["new"]["full"], 1)
        self.assertEqual(totals["unfamiliar"]["exact"], 1)
        self.assertEqual(singles(n, signals)["single_new"]["complete"], 1)
        signals[1][72] &= (1 << 608) - 1
        signals[0][240] ^= 1 << 480
        scores = assess(n, signals, probes)
        self.assertAlmostEqual(scores["new"]["full"], 17 / 18)
        self.assertEqual(scores["new"]["exact"], 1)
        self.assertAlmostEqual(scores["unfamiliar"]["exact"], 8 / 9)
        self.assertEqual(choose((1 << 608) | (1 << 616)), -1)
        self.assertEqual(choose(0), -2)

    def test_native_time_encoding_and_replay_reject_spurious_motor(self):
        _, diffusion = wiring(25)
        spikes = [(2, 1)] + [(160 + j, 151) for j in diffusion[2].nonzero()[0].tolist()]
        r = pack(
            {
                "training": [],
                "tests": [{"spikes": spikes, "changes": [0, 0]}],
                "timed_visual": DEFAULTS,
                "seed": 25,
                "weights": [[0.0001] * 4096] * 2,
            }
        )
        self.assertEqual(replay(r)["spikes"], 9)
        self.assertEqual(trace(r["tests"][0])[1], {1: 4})
        wrong = deepcopy(r)
        wrong["tests"][0]["events"].append([8101, format(1 << 612, "x")])
        with self.assertRaises(ValueError):
            replay(wrong)
        r["weights"][0][24] = 0.01
        with self.assertRaises(ValueError):
            replay(r)
        for t in (0, -1, 64001):
            with self.assertRaises(ValueError):
                trace({"events": [[t, "1"]]})
        with self.assertRaises(ValueError):
            pack({"training": [], "tests": [{"spikes": [(7, 2401), (7, 2401)]}]})

    def test_no_counterfactual_wins_from_tied_starts(self):
        def row(v):
            return {"new": {"full": v}}

        v = comparison(
            {i: {"paired": row(0.75), "other": row(0.75 if i == 0 else 0.5)} for i in range(3)},
            "new",
            "full",
            ["other"],
        )
        self.assertEqual(v["above_minimum"], 2)
        self.assertEqual(v["binomial_tail"], 0.5)

    def test_stress_tests_only_modify_designated_stimulus(self):
        cases = trials()
        self.assertEqual(cases[-1], {"cue": ()})
        self.assertEqual(len(cases) - 1, len(conditions()) * 72)
        for j, (view, q, s, early, late) in enumerate(conditions().values()):
            for x, y in zip(cases[:72], cases[j * 72 : (j + 1) * 72], strict=True):
                if q == "still" and view == "base":
                    self.assertEqual(x["cue"], y["cue"])
                elif q is None:
                    self.assertFalse(y["cue"])
                for a, b, dt in zip(x["frames"], y["frames"], (early, late), strict=True):
                    self.assertEqual(a["at"] + dt, b["at"])
                    if s == "still":
                        self.assertEqual(a["cue"], b["cue"])
