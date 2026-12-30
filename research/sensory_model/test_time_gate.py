"""Cross the firing threshold at the edges of the specified timing intervals."""

from itertools import product
from unittest import TestCase

from sensory_organization.audit_temporal import panel
from sensory_organization.temporal import mask

from . import audit_time_gate as audit
from .audit_orienting import schedule
from .clock_replay import front
from .orienting import PANEL, request
from .time_gate import FULL, MODES, designs


class Release(TestCase):
    def test_interrupted_questions_share_the_entire_prefix(self):
        plans = designs()
        self.assertEqual(set(plans), audit.NAMES)
        for name, spec in plans.items():
            self.assertEqual(spec["config"]["clock"], audit.settings(name))
            self.assertEqual(spec["modes"], audit.MODES)
        n = 31440
        questions = list(panel(n, True))
        probes = request(n, 0, plans["copy"])["probes"]
        for i, k in enumerate(PANEL):
            complete = probes[i + MODES.index("lead22") * len(PANEL)]
            for count, mode in enumerate(("abort1", "abort2"), 1):
                trial = probes[i + MODES.index(mode) * len(PANEL)]
                self.assertEqual(trial, complete | {"frames": complete["frames"][:count]})
                raw = {1: mask(trial["cue"])} | {
                    f["at"] + 1: mask(f["cue"]) for f in trial["frames"]
                }
                self.assertEqual(raw, schedule(n, k, mode, questions[k][0]))
                fired, eye = front(raw, FULL)
                self.assertEqual(eye, {})
                self.assertFalse(any((b >> 931) & 63 for b in fired.values()))

    def test_extreme_delays_and_repeated_electrodes(self):
        full = (1 << 24) - 1
        for start, end, offset_a, offset_b in product(
            (1201, 2201), (320, 440), (-400, 400), (-400, 400)
        ):
            # Use the largest possible first two groups and the maximum
            # time until the last four impulses. Both signs share every bit.
            raw = {
                1: (1 << 22) - 1,
                start: 2047,
                start + 150: 511 << 11,
                start + end: 15 << 20,
                start + 2400 + offset_a: full,
                start + 3600 + offset_b: full,
            }
            first = start + end
            events, inputs = front(raw, FULL)
            self.assertEqual([at for at, b in events.items() if b >> 931 & 63], [first + 50])
            self.assertEqual(inputs, {first + 600 + t: full for t in (0, 2400, 3600)})
            original = front({1: full, 2401: full, 3601: full}, FULL)[1]
            self.assertEqual({at - first + 1: b for at, b in inputs.items()}, original)
            events, _ = front(raw | {1: (1 << 23) - 1}, FULL)
            self.assertEqual(events[51] >> 931 & 63, 63)
