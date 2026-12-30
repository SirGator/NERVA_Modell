from collections import Counter
from unittest import TestCase

import numpy as np

from sensory_organization.foreground import VIEWS
from sensory_organization.temporal import mask

from .retinal_field import trial
from .retinal_roles import SEEDS, designs
from .retinal_thresholds import choices
from .selectivity import letters, mode, request
from .spatial import picture_bank


class EqualBudget(TestCase):
    def test_native_rgb_schedule_is_identical_in_every_intervention(self):
        for v in range(len(VIEWS)):
            jobs = [trial(v, s) for s in designs().values()]
            originals = jobs[0]
            self.assertEqual(len(originals["tests"]), 38)
            for x in jobs:
                self.assertEqual(x["tests"], originals["tests"])
                self.assertEqual(x["exposure"], originals["exposure"])
            for i in range(9):
                moving, off, on = [originals["tests"][j + i] for j in (9, 18, 27)]
                self.assertEqual(moving, off[:-1])
                self.assertEqual(moving, on[:-1])
                self.assertEqual(off[-1][0], on[-1][0])
                self.assertEqual(off[-1][1], [-v for v in on[-1][1]])

    def test_all_groups_only_once_with_same_port_schedule(self):
        spec = designs()
        self.assertEqual(len(Counter(letters(n, spec["legacy"]) for n in SEEDS)), 35)
        n = SEEDS[0]
        for w in (0, 1):
            original = request(n, w, spec["legacy"])
            self.assertEqual(original, request(n, w, mode(0.225, 0.37, rotation=n)))
            for key, condition in spec.items():
                frames = request(n, w, condition, eye=picture_bank(key))
                self.assertEqual(original["timed_visual"], frames["timed_visual"])
                self.assertEqual(len(frames["probes"]), 337)
                for x, y in zip(original["lessons"], frames["lessons"], strict=True):
                    self.assertEqual(x["effect"], y["effect"])
                    self.assertEqual(x["frames"][0]["at"], y["frames"][0]["at"])
                    self.assertEqual(mask(y["cue"]).bit_count(), 24)
                    self.assertEqual(mask(y["frames"][0]["cue"]).bit_count(), 24)

    def test_candidate_threshold_distinguishes_ties_from_silence(self):
        u = np.zeros((4, 4, 8))
        u[0, 0] = 0.24
        u[1, :2] = 0.24
        u[2, 2] = 0.34
        self.assertEqual(list(choices(u, 225)), [0, -1, 2, -2])
        self.assertEqual(list(choices(u, 255)), [-2, -2, 2, -2])
