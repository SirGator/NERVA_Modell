"""Exercise disposable activation changes on saved sensory models with known histories."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup
from .budget_replay import threshold_levels
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .question_confirmation import designs
from .question_shift import GRIDS, shifts
from .samples import stimulation, teaching
from .thresholds import Shift


class Diagnostic(TestCase):
    def test_registered_config_and_rounding_for_all_shifts(self):
        for profile in GRIDS:
            job = selection(1, [], [], question_memory=profile)
            cfg = job["timed_visual"]
            self.assertEqual(cfg, designs()["physical-" + profile]["config"])
            for spec in shifts(profile):
                probe = Shift(**spec)
                probe.apply(job)
                self.assertEqual(job["threshold_probes"], [spec])
                self.assertEqual(probe.levels(cfg), list(threshold_levels(cfg, spec)))
        args = setup().parse_args(
            ["predict", "model", "--gate-shift", "0.0", "--prediction-shift", "0.55"]
        )
        self.assertEqual((args.gate_shift, args.prediction_shift), (0.0, 0.55))

    def test_unsupported_circuits_changed_contacts_and_nonpositive_levels(self):
        for settings in ({}, {"selective": True}):
            with self.assertRaises(ValueError):
                Shift().apply(selection(1, [], [], **settings))
        with self.assertRaises(ValueError):
            Shift(prediction=-0.26).apply(selection(1, [], [], regulator=True))
        for bad in (True, "0.1", float("inf"), float("nan"), 1e100):
            with self.assertRaises(ValueError):
                Shift(gate=bad)
        cfg = selection(1, [], [], continuous=True)["timed_visual"]
        zero = Shift()
        data = {
            "timed_visual": cfg,
            "contacts": 20192,
            "tests": [],
            "threshold_probes": [
                {
                    "step": 96,
                    "levels": zero.levels(cfg),
                    "shift": {"gate": 0.0, "prediction": 0.0},
                    "unchanged_contacts": 20192,
                    "tests": [],
                }
            ],
        }
        zero.check(data)
        for k, v in (
            ("levels", [1.0] * 64),
            ("shift", {}),
            ("unchanged_contacts", 20191),
            ("tests", [{}]),
        ):
            bad = deepcopy(data)
            bad["threshold_probes"][0][k] = v
            with self.assertRaises(ValueError):
                zero.check(bad)


@skipUnless(executable().is_file(), "build sensory_organization first")
class VisualRecall(TestCase):
    def test_same_picture_recovers_two_opposite_answers_without_touching_the_parent(self):
        seed = 31301
        image = [stimulation("bold", "wim", "000", [(0, 0)] * 3)]
        exposure = [raw("stimuli")["bold", "h"]]
        further = teaching(seed, 1, offset=2, blocks=4, questions="uf")
        silent = []
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            for w, motor in enumerate((3, 1)):
                initial = Model.fit(
                    executable(),
                    d / f"before-{w}",
                    seed,
                    teaching(seed, w),
                    exposure,
                    question_memory="target",
                )
                learned = initial.predict(image)[0]
                self.assertEqual(learned["motor"], motor)
                later = Model.fit(executable(), d / f"after-{w}", seed, further, [], parent=initial)
                paths = [later.folder / k for k in (FIELD, VISUAL, META)]
                hashes = list(map(fingerprint, paths))
                row = later.predict(image, shift=Shift(prediction=0.55))[0]
                probe = row.pop("probe")
                self.assertEqual((probe["step"], probe["unchanged_contacts"]), (288, 20192))
                self.assertEqual(row["state"], "silent")
                self.assertEqual(probe["answer"]["motor"], motor)
                self.assertEqual(probe["answer"]["electrodes"], learned["electrodes"])
                silent.append(row)
                self.assertEqual(later.predict(image, shift=Shift())[0]["probe"]["answer"], row)
                self.assertEqual(later.predict(image), [row])
                self.assertEqual(list(map(fingerprint, paths)), hashes)
        self.assertEqual(silent[0], silent[1])
