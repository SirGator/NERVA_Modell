"""Mechanistic checks for E6 motor samples."""
from math import exp
from unittest import TestCase

from .context_drive import COPY, EXTRA, PORTS, components


def window(count, gain=1/64, direct=0, carry=0, extra=0):
    spikes = [[601, COPY]] + [[611, EXTRA+i] for i in range(count)]
    contacts = {source: [(0, direct if source == COPY else 1)] for _, source in spikes}
    measurement = carry*exp(-2) + direct*exp(-10/300) + count*gain + extra
    zero = [0 for _ in PORTS[1:]]
    prior = dict(start=1, drive=[carry]+zero)
    net = dict(start=601, end=48200, spikes=spikes, drive=[measurement]+zero)
    return net, prior, contacts, 300, gain


class ComponentTests(TestCase):
    def test_only_context_is_attenuated(self):
        port = components(*window(5, direct=0.1, carry=1))[0]
        self.assertAlmostEqual(port["carry"], exp(-2))
        self.assertAlmostEqual(port["direct"], 0.1*exp(-10/300))
        self.assertEqual(port["context"], 5/64)
        self.assertFalse(port["sufficient"])

    def test_nine_is_sufficient_and_ten_can_cross_threshold(self):
        for count in (9,10):
            port = components(*window(count,direct=0.1))[0]
            self.assertEqual(port["sufficient"], count <= 9)
            self.assertEqual(port["measured"] > 0.25, count == 10)
        self.assertFalse(components(*window(1, gain=1))[0]["sufficient"])

    def test_corruption_and_wrong_spike_times(self):
        with self.assertRaisesRegex(ValueError, "mismatch"):
            components(*window(1, extra=0.01))
        args = window(1)
        args[0]["spikes"][1][0] -= 1
        with self.assertRaisesRegex(ValueError, "pathway"):
            components(*args)

    def test_delayed_visual_feedback_does_not_enter_readout(self):
        args = window(2)
        args[2][4] = [(0, 0.9)]
        args[0]["spikes"].append([6201,4])
        self.assertEqual(components(*args)[0]["error"], 0)
