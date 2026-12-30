"""Reproduce the probes through a normal model and compare two independent weight calculations."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np

from sensory_organization.foreground import raw
from sensory_organization.temporal import inspect, simulate

from . import audit_timing_weights as audit
from .model import FIELD, META, VISUAL, Model, executable, fingerprint
from .onset_replay import Tissue
from .orienting import request
from .samples import stimulation, teaching
from .thresholds import Shift
from .timing_tissue import PROBES, TimingTissue, check_probe
from .timing_weights import MODES, SEEDS, designs, pairs


class Weights(TestCase):
    def test_registered_comparison_and_unchanged_net_count(self):
        self.assertEqual(list(SEEDS), list(audit.SEEDS))
        self.assertEqual(set(PROBES), audit.NAMES)
        self.assertEqual(list(MODES), audit.MODES)
        spec = designs()
        self.assertEqual(set(spec), audit.NAMES)
        for k in PROBES:
            self.assertEqual(spec[k], spec["unchanged"] | {"timing_probe": k})
            self.assertEqual(request(31560, 0, spec[k])["timing_probe"], k)
        data = {k: {"changed": [0, 0], "lead22": 3, "split22": 3} for k in PROBES}
        data["mean_inner"]["lead22"] = 5
        data["rotate_input"]["split22"] = 1
        counts = pairs({"31560": data})
        self.assertEqual(counts["mean_inner"]["lead22_loss"], 1)
        self.assertEqual(counts["mean_inner"]["lead22_gain"], 1)
        self.assertEqual(counts["mean_inner"]["lead22_wins"], 0)
        self.assertEqual(counts["rotate_input"]["split22_loss"], 1)
        self.assertEqual(counts["rotate_input"]["split22_gain"], 0)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_two_independent_reconstructions_from_paired_activity(self):
        for k, spec in designs().items():
            job = request(31560, 0, spec)
            job["lessons"] = job["lessons"][96:98]
            job["probes"] = [job["probes"][-1]]
            z = simulate(executable(), job)["response"]
            inspect(job, z)
            check_probe(z, k, episodes=2)
            observed = Tissue(31560, z["timed_visual"])
            observed.apply_probe(z)
            first, inner = z["timing_probe"]["weights"]
            np.testing.assert_array_equal(observed.w[:, :8].ravel(), first)
            np.testing.assert_array_equal(observed.w[:, 8:].ravel(), inner)
            first[2] = 0.5
            with self.assertRaises(ValueError):
                check_probe(z, k)
            with self.assertRaises(ValueError):
                observed.apply_probe(z)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_probe_on_disk_keeps_all_three_files_and_reports_both_timings(self):
        seed = 31440
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            model = Model.fit(
                executable(),
                d / "source",
                seed,
                teaching(seed, 0),
                [raw("stimuli")["bold", "h"]],
                regional=True,
                timing_tissue=TimingTissue(4),
            )
            trained, _ = model.flashes(d / "flashes")
            inputs = [stimulation("bold", "wim", "111", [(0, 0)] * 3)]
            paths = [trained.folder / k for k in (FIELD, VISUAL, META)]
            original = list(map(fingerprint, paths))
            for mode in PROBES:
                row = trained.predict(
                    inputs, timing_test="lead22", show_timing=True, timing_probe=mode
                )[0]
                probe = row.pop("probe")
                self.assertEqual(probe["step"], 192)
                self.assertEqual(probe["plan"], mode)
                self.assertEqual(row["timing"]["trigger_us"], 2368)
                self.assertEqual(
                    probe["answer"]["timing"]["trigger_us"],
                    2368 if mode in ("unchanged", "mean_inner", "rotate_inner") else 2173,
                )
                if mode == "unchanged":
                    self.assertEqual(probe["answer"], row)
                    self.assertEqual(probe["changed"], {"input": 0, "inner": 0})
            with self.assertRaises(ValueError):
                trained.predict(inputs, shift=Shift(), timing_probe="mean_both")
            self.assertEqual(original, list(map(fingerprint, paths)))
