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


class CursorTests(unittest.TestCase):
    def test_require_matched_intervention_in_both_directions(self):
        from pathlib import Path
        import tempfile
        from . import journal
        from .rest_view import cursor_control

        tests = {}
        for word, before, after in (("a7", ["a"], []), ("d7", [], ["a"])):
            tests[word] = dict(journal=word, outside=[dict(start=21, first_choice=22, matches_other=True,
                                                          original=dict(keys=before), observed=dict(keys=after))])
        checks = {"arms": {"K": dict(first_output_change=22, tests=tests)}}
        pair = dict(split=22, tests=tests, differences=[dict(window=21, outside_roi=18,
                                                            outside_xyxy_exclusive=[368, 86, 369, 104])])
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"control.json"
            journal.store(path, {"arms": {"K": pair}})
            self.assertFalse(cursor_control(None, checks))
            self.assertTrue(cursor_control(path, checks))
            tests["a7"]["journal"] = "unrelated"
            with self.assertRaisesRegex(ValueError, "does not match"):
                cursor_control(path, checks)
