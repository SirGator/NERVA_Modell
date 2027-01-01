"""E-28 trace arithmetic and streaming controls."""
from fractions import Fraction as F
from itertools import product
import unittest

from . import decaying_trace as model


class DecayingTrace(unittest.TestCase):
    def test_rounding_symmetry_and_bounds(self):
        for q, x in product(range(-127, 128), (0, 1)):
            after = model.update(q, x)
            self.assertLessEqual(abs(after), 127)
            self.assertEqual(after, -model.update(-q, 1 - x))
            numerator = 381 * (2 * x - 1) + q
            self.assertLessEqual(abs(4 * after - numerator), 2)
            if numerator % 4 == 2:
                self.assertGreater(abs(4 * after), abs(numerator))

    def test_all_2040_three_step_histories(self):
        for start in range(-127, 128):
            for a, b, c in product((0, 1), repeat=3):
                q = model.update(model.update(model.update(start, a), b), c)
                self.assertEqual(model.readback(q), (a << 2) | (b << 1) | c)
                expected = (48 * (2 * c - 1) + 12 * (2 * b - 1) + 3 * (2 * a - 1))
                self.assertLessEqual(abs(F(q, 127) - F(expected, 64)), model.RADIUS)

    def test_intervals_include_both_endpoints(self):
        for index, center in enumerate(model.CENTERS):
            for sign in (-1, 1):
                self.assertEqual(model.band(center + sign * model.RADIUS), index)
        self.assertIsNone(model.band(F(3, 128)))

    def test_evidence_precedes_current_spike(self):
        predictor, clock = model.calibrated(0, False)
        live = model.stream(predictor, 0, False, F(0), model.e27.ORDER, 3)
        cut = model.stream(predictor, 0, False, F(0), model.e27.ORDER, 3, cut=True)
        expected = 0
        for (x, z), (other, clean) in zip(live, cut, strict=True):
            self.assertEqual(x, other)
            if clean is not None:
                expected += clock.q * (1 if clean >= model.e26.MID else -1)
            clock.tick(x, z)
            self.assertEqual(expected, clock.total)
        result = clock.finish(64)
        self.assertEqual(result["matching_delays"], [3])
        self.assertEqual(result["proposal"], 3)

    def test_gap_resets_confirmation_but_preserves_history_and_memory(self):
        predictor, clock = model.calibrated(1, True)
        clock.delay = 1
        for i in range(6):
            for tick, (spike, value) in enumerate(
                model.stream(predictor, 1, True, F(0), model.e27.ORDER, 2)
            ):
                clock.tick(spike, None if i == 2 and tick == 16 else value)
            q = clock.q
            report = clock.finish(64)
            self.assertEqual(clock.q, q)
            self.assertEqual(report["valid"], 63 if i == 2 else 64)
            self.assertEqual(report["stored_delay"], 1 if i < 5 else 2)
            if i == 2:
                self.assertIsNone(report["proposal"])
                self.assertEqual(clock.confirmations, 0)

    def test_mixture_and_nonuniform_activity(self):
        controls = model.controls()
        for row in controls["mixed"]:
            self.assertEqual(row["band"], 2)
            self.assertEqual(row["matching_delays"], [])
            self.assertIsNone(row["stored_delay"])
            self.assertIsNone(row["register_delay"])
        biased = controls["silence_bias"][-1]
        self.assertEqual(biased["matching_delays"], [2])
        self.assertIsNone(biased["band"])
        self.assertEqual(biased["register_delay"], 2)
        self.assertIsNone(biased["stored_delay"])

    def test_one_wrong_reference_blocks_update_but_preserves_memory(self):
        predictor, trace = model.calibrated(0, False)
        register = model.BitClock(trace.bounds)
        for clock in (trace, register):
            clock.delay = 1
            spikes = []
            for t, (spike, value) in enumerate(
                model.stream(predictor, 0, False, F(0), model.e27.ORDER, 3)
            ):
                if t == 20:
                    value += 1 - 2 * spikes[t - 3]
                spikes.append(spike)
                clock.tick(spike, value)
            report = clock.finish(64)
            self.assertTrue(report["complete"])
            self.assertEqual(report["matching_delays"], [])
            self.assertEqual(report["stored_delay"], 1)

    def test_horizon_and_correlated_inputs(self):
        controls = model.controls()
        self.assertEqual(controls["period_two"][-1]["matching_delays"], [1, 3])
        self.assertIsNone(controls["period_two"][-1]["stored_delay"])
        for key in ("four_ticks", "other_source"):
            self.assertEqual(controls[key][-1]["band"], 0)
            self.assertIsNone(controls[key][-1]["stored_delay"])
        alias = controls["period_three"][-1]
        self.assertEqual(alias["register_delay"], 1)
        self.assertEqual(alias["stored_delay"], 1)

    def test_relearn_and_return(self):
        for swapped in (False, True):
            phases = model.transition(swapped)
            for phase in phases:
                self.assertEqual(phase["test"]["masks"], 768)
                for delay, rows in zip(phase["physical"], phase["series"], strict=True):
                    self.assertEqual(rows[-1]["stored_delay"], delay)
                    self.assertEqual(rows[-1]["register_delay"], delay)
                    self.assertTrue(all(row["band"] == delay for row in rows))


if __name__ == "__main__":
    unittest.main()
