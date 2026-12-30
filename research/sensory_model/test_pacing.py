from collections import Counter
from unittest import TestCase

from sensory_organization.temporal import mask

from .audit_pacing import timecourse
from .audit_pacing_confirmation import paired
from .clock_replay import front, split
from .pacing import CLOCK, PANEL, perturb, request, variant
from .pacing_confirmation import comparisons


class Pacing(TestCase):
    def test_jitter_retains_every_electrode_and_has_an_independent_schedule(self):
        seed = 30919
        ref = request(seed, 0, variant(CLOCK))["probes"]
        for i, k in enumerate(PANEL):
            z = ref[i]
            target = {t["at"]: mask(t["cue"]) for t in z["frames"]}
            cue = mask(z["cue"])
            goal = (cue, target.get(2400, 0), target.get(3600, 0))
            for mode in ("nominal", "spread", "corners", "offset", "scatter", "outside"):
                q = perturb(z, seed, k, mode)
                observed = {1: mask(q["cue"])} | {x["at"] + 1: mask(x["cue"]) for x in q["frames"]}
                self.assertEqual(observed, timecourse(seed, k, mode, goal))
                if mode != "outside":
                    _, release = front(observed, CLOCK)
                    self.assertEqual(release, {601: cue} | {t + 601: b for t, b in target.items()})
                self.assertEqual(
                    Counter(i for y in z["frames"] for i in y["cue"]),
                    Counter(i for y in q["frames"] for i in y["cue"]),
                )

    def test_clock_has_no_knowledge_of_frame_identity(self):
        first = (1 << 24) - 1
        self.assertEqual(front({1: 1, 2401: 8}, CLOCK), ({1: 1 << 675, 2401: 8 << 675}, {}))
        _, out = front({1: first, 2001: 3, 4001: 7}, CLOCK)
        self.assertEqual(out, {601: first, 3001: 3, 4201: 7})
        _, outside = front({1: first, 1901: 3, 4101: 7}, CLOCK)
        self.assertEqual(outside, {601: first})
        raw = {"events": [[1, format(first << 675, "x")]]}
        with self.assertRaises(ValueError):
            split(raw, CLOCK)

    def test_margin_is_strict_and_counts_independent_starts_only(self):
        starts = {
            n: {
                k: {"offset": {"full": v}, "scatter": {"full": v}}
                for k, v in (("buffer", 1), ("direct", 0.5), ("brief", 0 if n % 2 else 0.5))
            }
            for n in range(24)
        }
        x = {"starts": starts, "comparisons": comparisons(starts)}
        paired(x)
        self.assertEqual(x["comparisons"]["offset-direct"]["above_margin"], 0)
        self.assertEqual(x["comparisons"]["scatter-brief"]["above_margin"], 12)
