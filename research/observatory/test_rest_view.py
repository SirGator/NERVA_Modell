import unittest

from .rest_view import timeline


class PlayerClockTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(t=11, decided=25, sent=["d"]), dict(t=58, decided=72, sent=[])]
        self.clock = [dict(captured=i*10, frame=i, fps=10, repeated=0) for i in range(10)]
        self.actions = [dict(origin="neuronal", type="keys", values=keys, t=t)
                        for keys, t in ((["d"], 26), ([], 41), ([], 73))]

    def test_wait_for_release_then_clamp_to_before_next_choice(self):
        self.assertEqual(timeline(self.rows, self.actions, self.clock),
                         dict(boundaries=[5, 8], stops=[2, 7, 9], n=10))

    def test_missing_frame_or_flank(self):
        self.actions[1]["t"] = 71
        with self.assertRaisesRegex(ValueError, "no image"):
            timeline(self.rows, self.actions, self.clock)
        with self.assertRaisesRegex(ValueError, "actuator"):
            timeline(self.rows, self.actions[1:], self.clock)
        self.clock[1]["repeated"] = 1
        with self.assertRaisesRegex(ValueError, "10 Hz"):
            timeline(self.rows, self.actions, self.clock)
