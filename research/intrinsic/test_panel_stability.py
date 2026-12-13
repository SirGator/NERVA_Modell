"""H178. Synthetic prefixes and exact counterexamples for the offline sweep."""
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from . import panel_stability as study
from .dendrite import Dendrites


class PanelStability(unittest.TestCase):
    def test_border_row_is_moved_with_panel(self):
        rng = np.random.default_rng(178)
        grid = rng.integers(0, 154, (126, 101), dtype=np.int16)
        fixed = grid.copy()
        self.assertEqual(study.HEIGHT, 27)
        encoded = study.shift.sweep(grid, study.HEIGHT)
        for offset in range(grid.shape[1]):
            moved = fixed.copy()
            moved[:27] = np.roll(fixed[:27], offset, axis=1)
            full = study.shift.fields.encode(study.shift.fields.counts(moved))
            np.testing.assert_array_equal(encoded[offset], full)
        old = fixed.copy()
        old[:26] = np.roll(fixed[:26], 1, axis=1)
        self.assertFalse(np.array_equal(encoded[1], study.shift.fields.encode(study.shift.fields.counts(old))))
        np.testing.assert_array_equal(grid, fixed)

    def test_signed_currents_and_partition_from_two_opposite_populations(self):
        p, z = study.PORTS
        q = np.full((4, 4096), 127, dtype=np.int64)
        q[0] = 255
        q[1] = 0
        q[3, -256:] = 128
        for n in (192, 240, 288):
            # Half the observations have x=254 and excite p only. The others
            # have x=0 and excite z only. Exact channel mean is 127.
            d = Dendrites()
            d.n = n
            d.sx.fill(127*n)
            d.sz[[p, z]] = 512*n
            d.sxz[p] = 254*512*n
            original, down, rest = study.components(d, q)
            unit = (n//2)**2 * 254 * 1024
            self.assertEqual(original.dtype, np.int64)
            self.assertEqual(original[p], 4096*unit)
            self.assertEqual(original[z], -4096*unit)
            self.assertEqual(np.count_nonzero(original), 2)
            for i, sign in enumerate((1, -1)):
                a, b = 256*unit*sign, 3840*unit*sign
                np.testing.assert_array_equal(down[i], [a, -a, 0, a])
                np.testing.assert_array_equal(rest[i], [b, -b, 0, 0])
            self.assertEqual(d.n, n)
        for bad in (q+1, q.astype(np.int32), q[:, :-1]):
            with self.assertRaisesRegex(ValueError, "bounds"):
                study.components(d, bad)
        d.sxz[p, 0] += 1
        with self.assertRaisesRegex(ValueError, "joint bounds"):
            study.components(d, q)

    def test_rate_crossings_and_movement_are_distinct(self):
        # The cycle -2, 0, 1, -4 changes rate twice, with zero on the slow side.
        a = np.array([-1, 0, 0, -2], dtype=np.int64)
        b = np.array([-1, 0, 1, -2], dtype=np.int64)
        data = study.movement(a, b)
        self.assertEqual([data[k] for k in ("current", "one", "half", "zeros", "changes", "first")],
                         [-2, 0, 1, 1, 2, 1])
        self.assertEqual([data[k] for k in ("span", "shifted", "l1", "max_delta", "max_offset")],
                         [5, 3, 7, 3, 2])
        self.assertEqual((data["both_needed"], data["crossings"]), (1, 2))
        # Closing the cycle contributes a second crossing even with one changed offset.
        closed = study.movement(np.array([0, 1, -1], dtype=np.int64), np.zeros(3, dtype=np.int64))
        self.assertEqual((closed["changes"], closed["crossings"]), (1, 2))
        a[0] = np.iinfo(np.int64).min
        with self.assertRaisesRegex(ValueError, "partial currents"):
            study.movement(a, b)

    def test_crossed_pairs_can_block_a_shared_threshold(self):
        # The two un-crossed pairs have positive gaps. The weak first copy
        # ties the strongest second wait at different offsets.
        values = np.array([[1, 3], [0, 0], [3, 4], [-1, 1]], dtype=np.int64)
        group, pairs = study.separation(values)
        self.assertEqual(group["ordered_offsets"], 2)
        self.assertFalse(group["threshold"])
        self.assertEqual({(p["copy"], p["wait"]): p["threshold"] for p in pairs},
                         {(50, 51): True, (50, 53): False, (52, 51): True, (52, 53): True})
        values[3, 1] = 0
        group, _ = study.separation(values)
        self.assertTrue(group["threshold"])
        self.assertFalse(group["stable_zero"])
        values[1::2] = -1
        self.assertTrue(study.separation(values)[0]["stable_zero"])
        with self.assertRaisesRegex(ValueError, "four rows"):
            study.separation(values[:3])

    def test_equal_duration_contrasts(self):
        rows = []
        for arm in study.STAGES:
            for cue in "pz":
                for task in range(50, 54):
                    a = np.full(4, 1 if task%2 == 0 else -1, dtype=np.int64)
                    if arm == "AB" and task == 50:
                        a[2] = -1
                    b = np.zeros_like(a)
                    rows.append(dict(arm=arm, cue=cue, task=task, d96=a.tolist(), rest=b.tolist(),
                                     **study.movement(a, b)))
        summary = study.summarize(rows)
        self.assertEqual(len(summary["start"]["pairs"]), 8)
        self.assertEqual(summary["AB"]["counts"]["changes"], 2)
        contrast = study.compare(summary)
        self.assertEqual(contrast["AB_minus_BB"]["changes"], 2)
        self.assertEqual(contrast["mixed_minus_repeated"]["stable_zero"], -2)
        self.assertFalse(any(contrast["BA_minus_AA"].values()))
        with self.assertRaisesRegex(ValueError, "condition coverage"):
            study.summarize(rows[:-1]+[rows[0]])

    def test_incomplete_course_stops_before_reading_any_state(self):
        with patch.object(study.k, "read", return_value={"protocol": "H176"}) as read, \
                patch.object(study, "memory") as memory:
            with self.assertRaisesRegex(ValueError, "completed"):
                study.measure(Path("example"))
            read.assert_called_once_with(Path("example/train/meta.json"))
            memory.assert_not_called()

    def test_setup_only_coverage_and_zero_offset_prediction(self):
        root = Path("example")
        files = {root/"study.json": dict(study="H176", setup="ok", artifacts={"start.nvm": "ok"}),
                 root/"setup/meta.json": dict(entries=[dict(index=t, scene="A", image="blank")
                                                        for t in range(50, 54)])}
        runs, currents, models = [], {}, {}
        for arm, n in study.STAGES.items():
            path = "start.nvm" if arm == "start" else f"train/states/{arm}-0.nvm"
            models[root/path] = Dendrites()
            models[root/path].n = n
            if arm != "start":
                runs.append(dict(arm=arm, count=48, pending=[], save=path, before="ok", after="ok",
                                 old="start.nvm" if n == 240 else f"train/states/{arm[0]}-0.nvm",
                                 tick=study.lab.START+(n-240)*32))
                currents[arm] = dict(signed=[[0]*29 for _ in range(12)])
        files[root/"train/meta.json"] = dict(protocol="H176", role="train", completed=True,
                                             setup="ok", study="ok", runs=runs)
        reference = dict(source="ok", training="ok", currents=currents)
        # Reduce only the number of positions. The histogram itself has a separate full-image test.
        with patch.object(study.k, "read", side_effect=files.__getitem__), \
                patch.object(study.journal, "fingerprint", return_value="ok"), \
                patch.object(study, "memory", side_effect=models.__getitem__), \
                patch.object(study.predict, "predict", return_value=reference), \
                patch.object(study.k, "pixels", return_value=bytes(800*4*3)), \
                patch.object(study.predict, "image", return_value=np.zeros(4096, dtype=np.int64)), \
                patch.object(study, "WIDTH", 4), patch.object(study.shift, "WIDTH", 4), \
                patch.object(study.shift, "sweep", return_value=np.zeros((4, 4096), dtype=np.int64)):
            result = study.measure(root)
            self.assertEqual(len(result["rows"]), 56)
            self.assertTrue(all(r["zeros"] == 4 for r in result["rows"]))
            self.assertEqual(set(result["summary"]), set(study.STAGES))
            # Changing an unselected cell must also fail the 29-channel zero-offset check.
            currents["A"]["signed"][0][0] = 1
            with self.assertRaisesRegex(ValueError, "zero-offset prediction"):
                study.measure(root)
            runs[-1]["old"] = "train/states/A-0.nvm"
            with self.assertRaisesRegex(ValueError, "training history"):
                study.histories(root)
