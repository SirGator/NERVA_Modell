from copy import deepcopy
from unittest import TestCase, skipUnless

from sensory_organization.foreground import VIEWS, compress

from .model import compute, executable, field
from .retinal_support import KEYS, MODES, designs, inputs, noise, trial
from .support_replay import Supported


class LocalTissue(TestCase):
    def test_interventions_present_the_same_raw_data(self):
        for i, v in enumerate(VIEWS):
            rows = inputs(v)
            self.assertEqual(len(rows), len(MODES) * len(KEYS))
            base = trial(i, designs()["relay"])
            for spec in designs().values():
                job = trial(i, spec)
                self.assertEqual(base["exposure"], job["exposure"])
                self.assertEqual(base["tests"], job["tests"])
            for label in ("off", "on"):
                fresh = noise(v, "two_" + label)
                old = noise(v, "known_" + label)
                self.assertTrue(all(p in {x for x, c in base["exposure"][0]} for p, c in old))
                self.assertEqual([c for p, c in fresh], [c for p, c in old])
                for f in rows[len(KEYS) : 2 * len(KEYS)]:
                    self.assertFalse({p for p, c in old + fresh}.intersection(p for p, c in f))

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_compact_replay_checks_contacts_spikes_and_plasticity(self):
        def pattern(*indices):
            return [[i, [255, 255, 255]] for i in indices]

        exposure = pattern(0, 1, 2, 3, 1280, 1281, 1282, 1283)
        pair = pattern(0, 1)
        for low, high in [(1, 4), (2, 3)]:
            job = field([exposure], [pair, exposure, pattern(41, 42), []])
            job["settings"].update(
                spatial="paired",
                support=designs()["learn"]
                | {
                    "center": 0.985,
                    "lateral": 0.01,
                    "span": {"radius": 4, "inner": low, "outer": high},
                },
            )
            result = compress(compute(executable(), "--foreground", job))
            model = Supported(result, result["settings"])
            model.frame(exposure, result["exposure"][0], True)
            model.check_weights(result)
            for x, out in zip(job["tests"], result["tests"], strict=True):
                model.frame(x, out)
            self.assertGreater(model.counts["support_updates"], 0)
            wrong = deepcopy(result)
            wrong["centers"][0] = 0.32
            with self.assertRaises(ValueError):
                model.check_weights(wrong)
            with self.assertRaises(ValueError):
                Supported(result | {"contacts": result["contacts"] - 1}, result["settings"])
            f = deepcopy(result["tests"][1])
            f["events"] = [t for t in f["events"] if t[0] != 341]
            with self.assertRaises(ValueError):
                model.frame(exposure, f)
