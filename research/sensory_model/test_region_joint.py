"""Cross-check timings, readouts, pairing and rejection of corrupt transfer records."""

import unittest
from copy import deepcopy

from sensory_organization.trials import read

from . import region_delay as delay
from . import region_joint as joint


class Scores(unittest.TestCase):
    def test_strict_transfer_needs_both_closer(self):
        templates = ([0, 2], [2, 0])
        self.assertTrue(joint.discriminated(templates, ([0, 3], [2, 1])))
        self.assertFalse(joint.discriminated(templates, ([0, 3], [1, 1])))
        self.assertFalse(joint.discriminated(templates, ([0, 3], [0, 2])))
        self.assertFalse(joint.discriminated(([0], [0]), ([0], [0])))

    def test_timing_and_count_priority(self):
        for pulses, choice in [
            ([], None),
            ([[1, 1], [3, 1]], None),
            ([[3, 2], [1, 4]], 3),
            ([[1, 2], [3, 3], [3, 15003]], 3),
        ]:
            out = {"pulses": pulses, "choice": choice}
            self.assertEqual(joint.verify_output(out), len({c for c, t in pulses}))
            with self.assertRaises(ValueError):
                joint.verify_output(out | {"choice": 1 if choice != 1 else None})
        with self.assertRaises(ValueError):
            joint.verify_output({"pulses": [[1, 50000]], "choice": 1})

    def test_motor_control_needs_two_distinct_active_channels(self):
        self.assertTrue(joint.stable([[3, 1]] * 3))
        self.assertFalse(joint.stable([[1, 1]] * 3))
        self.assertFalse(joint.stable([[None, 3]] * 3))
        self.assertFalse(joint.stable([[1, 3], [3, 1], [1, 3]]))

    def test_matched_effect_excludes_reference(self):
        self.assertEqual(joint.paired([list(range(16)) + [999]], 4), [4] * 8)


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = read(joint.ARCHIVE)
        cls.delay = read(delay.ARCHIVE)

    def test_full_cohort(self):
        result = joint.summarize(self.primary)
        self.assertEqual(result["primary"][2]["signs"], [18, 6, 0])
        with self.assertRaises(ValueError):
            joint.summarize(self.primary[:-1])

    def test_sensor_timing_and_trial_integrity(self):
        for field in ("input", "trials"):
            x = deepcopy(self.primary[0])
            x[field].pop()
            with self.assertRaises(ValueError):
                joint.audit(x)
        x = deepcopy(self.primary[0])
        x["input"][0][1] += 1
        with self.assertRaises(ValueError):
            joint.audit(x)

    def test_pause_follows_identical_motor_history(self):
        x = list(self.delay)
        x[1] = deepcopy(x[1])
        x[1]["trials"].reverse()
        with self.assertRaisesRegex(ValueError, "pre-intervention"):
            delay.summarize(x)
        with self.assertRaises(ValueError):
            delay.summarize(x[::-1])

    def test_voltage_is_read_as_ieee_bytes(self):
        panel = deepcopy(self.delay[0]["trials"])
        for t in panel:
            t["voltage"] = [0x3F800000 if t["right"] else 0] * 64
        output = delay.voltage_readout(panel)
        self.assertEqual(output["rms_16"], 1)
        self.assertEqual(output["coarse_80"], 1)
        panel[0]["voltage"][0] = 0x7FC00000
        with self.assertRaises(ValueError):
            delay.voltage_readout(panel)

    def test_slow_intervention_reaches_end_of_silent_gap(self):
        # The long gap adds 64 ms. A switch at the last event instead of the
        # observation boundary reproduces the much faster passive decay.
        result = delay.summarize(self.delay)
        self.assertEqual(result["contrasts"]["context_80"]["slow"]["signs"], [10, 14, 0])
        rms = result["means"]
        for learning in (0, 1):
            normal = rms["rms_80"][learning][0] / rms["rms_16"][learning][0]
            slow = rms["rms_80"][learning][1] / rms["rms_16"][learning][1]
            self.assertLess(normal, 0.05)
            self.assertGreater(slow, 0.18)

    def test_regional_readouts_and_spatial_control(self):
        from . import region_local as local

        panel = read(local.ARCHIVE)
        s = local.summarize(panel)
        self.assertEqual(s["means"]["context_80"], s["means"]["part2_80"])
        self.assertEqual(s["local_minus_dispersed"]["part2_80"]["signs"], [11, 12, 1])
        altered = deepcopy(panel[2])
        altered["slow_cells"] = [16, 16, 16, 16]
        with self.assertRaises(ValueError):
            local.measure(altered)
        altered = deepcopy(panel[2])
        altered["trials"][0]["parts"][1][0] += 1
        with self.assertRaises(ValueError):
            local.measure(altered)
