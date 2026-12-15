"""Small regressions independent of the full simulation grid."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .diagnose import design, width
from .fit_models import calibration, crossed, interval
from .metrics import codes, compare, effective, read, summarize
from .replay import confirm
from .run_confirm import sample
from .run_regions import regional, vm_cases
from .run_screening import calibrate, contrasts, controls, matching, matrix
from .run_small import initial
from .runner import ROOT, generate, load, stage


class Experiments(unittest.TestCase):
    def test_strict_decisions(self):
        self.assertEqual(compare(set(), [{1}, set()], 1)[:2], (0, -2))
        self.assertEqual(compare({1}, [{1}, {1}], 1)[:2], (0, -1))
        self.assertEqual(compare({1}, [{1}, {2}], 0)[:2], (1, 0))
        left, right = codes([(2500, 0)]), codes([(6500, 0)])
        self.assertEqual(left["bin1"], right["bin1"])
        self.assertNotEqual(left["bin4"], right["bin4"])
        self.assertIsNone(effective([{0}, {0}]))
        self.assertEqual(effective([{0}, {1}]), 1.0)

    def test_crossed_units(self):
        v = [{"seed": i, "family": j, "y": i + j} for i in [1, 2] for j in [3, 4]]
        self.assertEqual(interval(crossed(v, lambda r: r["y"]))[0], 5.0)
        for broken in (v[1:], v + [v[0]]):
            with self.assertRaises(ValueError):
                crossed(broken, lambda r: r["y"])

    def test_calibration_reconstructs_locked_surface(self):
        rows = [r for r in read(ROOT / "results/scores.csv.gz") if r["series"] == "matrix"]
        from .metrics import csv_write

        with TemporaryDirectory() as work:
            folder = Path(work) / "matrix"
            folder.mkdir()
            csv_write(folder / "scores.csv", rows)
            fit = calibration(folder.parent)
        old = load(ROOT / "prereg/forecasts.json")
        self.assertEqual(fit["calibration"], old["calibration"])
        for key, m in fit["models"].items():
            for case, p in m["predictions"].items():
                self.assertTrue(np.isclose(p, old["models"][key]["predictions"][case], rtol=1e-8))

    def test_layout_and_checkpoint_replay(self):
        expected = load(ROOT / "manifests/runs.json.gz")["small"]["expected"]
        with TemporaryDirectory() as work:
            folder = Path(work) / "small"
            stage(folder, initial(), 1)
            confirm(folder, expected)
            for spec in initial():
                rec = load(folder / (spec["id"] + ".json.gz"))
                row, _, _ = summarize(rec, generate(1, False, 14))
                self.assertEqual(row["queries"], 18)
                self.assertEqual(row["s"], 4096)
                self.assertTrue(rec["result"]["snapshot"])

    def test_frozen_design(self):
        archive = load(ROOT / "manifests/runs.json.gz")
        cal = [r for r in read(ROOT / "results/scores.csv.gz") if r["series"] == "calibration"]
        for name, rows in [
            ("calibration", calibrate()),
            ("controls", controls(matching(cal))),
            ("matrix", matrix()),
            ("contrasts", contrasts()),
            ("confirm", sample(0)),
            ("replicate", sample(100)),
            ("regions", regional()),
            ("debian", vm_cases()),
            ("width", width()),
            ("diagnosis", design()),
        ]:
            self.assertEqual(archive[name]["manifest"]["specs"], rows)
