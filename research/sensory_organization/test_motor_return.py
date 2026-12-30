from collections import Counter
from copy import deepcopy
from unittest import TestCase

from .audit_return import match
from .motor_return import build, exact_sequence, trigger
from .return_confirmation import arms


class MotorReturn(TestCase):
    def test_histories_and_trajectory_timing(self):
        for swap in range(2):
            for rule in range(2):
                by_name = arms(swap, rule)
                jobs = [
                    build(30201, 0, by_name[k]) for k in ("base", "mixed_exposure", "mixed_reply")
                ]
                for j in jobs:
                    self.assertEqual(len(j["lessons"]), 36)
                    p = j["forecast"]
                    self.assertEqual(len(p["exposure"]), 48)
                    self.assertEqual(len(p["probes"]), 125)
                    self.assertEqual(set(p["outputs"] + p["reply"]["outputs"]), set(range(4)))
                    for i in range(24):
                        frames = p["probes"][i:120:24]
                        self.assertEqual(
                            [x["feedback"] for x in frames], [None, 5200, 5200, 7000, 7000]
                        )
                        self.assertEqual(
                            [x["reverse"] for x in frames], [False, False, True, True, False]
                        )
                        self.assertEqual(
                            len({(q["cue"], q["context"], q["state"]) for q in frames}), 1
                        )
                a, b, c = (j["forecast"] for j in jobs)
                self.assertEqual(a["reply"], b["reply"])
                self.assertEqual(a["exposure"], c["exposure"])
                self.assertEqual(
                    [lamp for lamp, _ in a["reply"]["practice"]],
                    [lamp for lamp, _ in c["reply"]["practice"]],
                )
                self.assertEqual(sorted(Counter(a["reply"]["practice"]).values()), [4, 4])
                self.assertEqual(sorted(Counter(c["reply"]["practice"]).values()), [2, 2, 2, 2])

    def test_entire_stream_even_outside_scoring_windows(self):
        outputs = [3, 2]
        frames = [{"after": [[643, 5199]]} for _ in range(5)]
        frames[2]["after"].append([642, 7700])
        frames[3]["after"].append([642, 7000])
        self.assertTrue(exact_sequence(frames, outputs, 0))
        self.assertFalse(exact_sequence(frames, outputs, 1))
        for index, value in [
            (0, [[643, 5200]]),
            (1, [[643, 4000], [642, 64000]]),
            (2, [[643, 3999], [642, 7701]]),
            (3, [[643, 3999], [642, 6999]]),
            (4, []),
        ]:
            bad = deepcopy(frames)
            bad[index]["after"] = value
            self.assertFalse(exact_sequence(bad, outputs, 0))
        self.assertEqual(trigger({"after": []}, outputs, 3301, 5200), -2)
        self.assertEqual(trigger({"after": [[642, 3301], [643, 5199]]}, outputs, 3301, 5200), -1)

    def test_feedback_never_changes_previous_events_and_respects_the_refractory_period(self):
        frames = []
        for t, flip in [(None, False), (5200, False), (5200, True), (7000, True), (7000, False)]:
            late = [[642, 4241]]
            if t and (flip or t > 5200):
                late.append([916 + int(flip), t])
            if flip:
                late.append([643, t + 1500])
            frames.append(
                {
                    "before": [[640, 1591], [916, 2741]],
                    "after": late,
                    "action": 0,
                    "lamp": int(flip),
                }
            )

        def inspect():
            return match(frames, [640, 641, 642, 643], [{916}, {917}], 0, 0, 0, 0)

        self.assertTrue(inspect()["sequence"])
        frames[1]["after"].append([916, 5200])
        with self.assertRaises(ValueError):
            inspect()
        frames[1]["after"].pop()
        frames[2]["after"][0][1] = 4242
        with self.assertRaises(ValueError):
            inspect()
