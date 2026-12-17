"""Public checks on geometry, intervention, receipts and the measured stimulus families."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, export, verify


class Parallax(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.load(c.ARCHIVE)
        cls.tables, cls.stats = verify.evaluate(cls.data)

    def test_only_camera_transform_changes(self):
        old = c.operator("translation").splitlines()
        new = c.operator("rotation").splitlines()
        changed = [(x.strip(), y.strip()) for x, y in zip(old, new, strict=True) if x != y]
        self.assertEqual(changed, [("context.scene.camera.location.x = self.pose * 0.25",
                                    f"context.scene.camera.rotation_euler.y = -self.pose * {c.YAW!r}")])
        self.assertEqual(c.operator("translation"), (c.viewport.HERE / "viewport.py").read_text())

    def test_depth_swap_and_angular_size(self):
        self.assertEqual(verify.depth("near_left", "cyan"), 4)
        self.assertEqual(verify.depth("near_right", "cyan"), 8)
        for panel in verify.PANELS:
            for condition in c.CONDITIONS:
                for pose in range(-2, 3):
                    a, b = [verify.bearing(scene, condition, panel, pose) for scene in c.SCENES]
                    if condition == "rotation" or pose == 0:
                        self.assertEqual(a, b)
                    else:
                        self.assertAlmostEqual(abs(a - b), abs(pose) / 32)
        central = deepcopy(self.data["panels"][self.stats["initial_rgb"][0]])
        central["cyan"]["width"] = central["amber"]["width"] + 3
        self.assertEqual(verify.registration(central)["size_ok"], 0)

    def test_no_hidden_untyped_observations(self):
        for index, field, value in ((0, "reports", [["right"], []]), (1, "reports", [["left"]]),
                                    (1, "event", None), (1, "after_pose", 1), (2, "before", "unobserved")):
            sessions = deepcopy(self.data["sessions"])
            sessions[0]["rows"][index][field] = value
            with self.assertRaises(ValueError):
                export.receipts(sessions)
        sessions = deepcopy(self.data["sessions"])
        sessions[-1]["readonly"][0] = False
        with self.assertRaises(ValueError):
            export.receipts(sessions)

    def test_sensor_coverage(self):
        for name, count in verify.FIELDS.items():
            broken = dict(self.data[name])
            broken[next(iter(broken))] = [[200, count * 6]]
            with self.assertRaises(ValueError):
                verify.validate(self.data | {name: broken})
        with self.assertRaises(ValueError):
            verify.validate(self.data | {"phasic": self.data["phasic"][:-1]})

    def test_quiet_cases_are_preserved(self):
        rows = self.tables["steps.csv"]
        self.assertEqual([sum(r["kind"] == k for r in rows) for k in ("move", "wait", "bound")], [32, 40, 8])
        self.assertTrue(all(r["phasic_ok"] and r["optical"] for r in rows))
        self.assertTrue(all(r["changed_pixels"] == 0 for r in rows if r["kind"] != "move"))

    def test_time_codes_preserve_under_revisit_drift(self):
        drift = [p for sequence in self.data["pixels"] for p in sequence if p["different_pixels_from_first_view"]]
        self.assertEqual(len(drift), 16)
        self.assertEqual(max(p["different_pixels_from_first_view"] for p in drift), 2)
        self.assertEqual(max(p["max_channel_from_first_view"] for p in drift), 1)
        for session in self.data["sessions"]:
            for name in verify.FIELDS:
                for row in session["rows"]:
                    ref = session["camera_positions"][str(row["after_pose"])]
                    self.assertEqual(self.data[name][row["after"]], self.data[name][ref])

    def test_matching_optical_worlds_and_sensory_effects(self):
        self.assertEqual(len(self.stats["initial_rgb"]), 1)
        self.assertTrue(self.stats["central_gate"] and self.stats["rotation_gate"])
        for row in self.tables["paired.csv"]:
            if row["condition"] == "rotation":
                self.assertEqual((row["rgb"], row["coarse"], row["stimuli"], row["pulse"]), (1, 1, 1, 1))
            else:
                self.assertEqual(row["coarse"], int(row["pose"] == 0))
                self.assertEqual(row["stimuli"], int(row["pose"] == 0))
        motion = {r["step"] for r in self.tables["steps.csv"] if r["kind"] == "move"}
        self.assertEqual(motion, {r["step"] for r in self.tables["paired.csv"] if not r["pulse"]})
