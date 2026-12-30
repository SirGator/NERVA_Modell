from unittest import TestCase

from .forecast import validate_frame
from .motor_return import build
from .trigger_period import designs, predicted_triggers


class Periods(TestCase):
    def test_incoming_projection_at_exact_boundary_and_concurrent_outputs(self):
        for period in (1200, 32000):
            frame = {
                "before": [],
                "after": [
                    [632, 3441],
                    [633, 3441],
                    [634, 3441 + period - 1],
                    [635, 3441 + period],
                    [610, 3441],
                    [616, 3441],
                ],
            }
            self.assertEqual(
                predicted_triggers(frame, [3, 0], period),
                [(3641, 0), (3641, 1), (3641 + period, 0)],
            )

    def test_probe_repetition_is_limited_to_recovered_response_ports(self):
        j = build(30200, 0, designs()["0-0-32000"])
        p = j["forecast"]
        reply = p["reply"]["outputs"][0]
        ch = 640 + reply
        cell = 608 + reply * 8
        q = p["probes"][0]

        def frame(i, dt):
            return {
                "before": [[644 + j, 1] for j in sorted(q["context"])],
                "after": [[i, 3641], [i, 3641 + dt]],
                "action": None,
                "lamp": None,
                "changes": [[0, 0], [0, 0]],
            }

        for c, dt in [(cell, 4900), (ch, 32000)]:
            validate_frame(frame(c, dt), q, p, 400, False, recovery_period=4900)
            with self.assertRaises(ValueError):
                validate_frame(frame(c, dt - 1), q, p, 400, False, recovery_period=4900)
            with self.assertRaises(ValueError):
                validate_frame(frame(c, dt), q, p, 400, False)
            with self.assertRaises(ValueError):
                validate_frame(frame(c, dt), q, p, 400, True, recovery_period=4900)
        with self.assertRaises(ValueError):
            validate_frame(
                frame(640 + p["outputs"][0], 32000), q, p, 400, False, recovery_period=4900
            )
