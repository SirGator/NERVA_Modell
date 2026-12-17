"""Tests of encoding and native fork isolation using a synthetic fixture."""
from hashlib import sha256
from itertools import product
import unittest

from . import study


def fixture():
    rows = []
    for scene, condition, pose in product(study.SCENES, study.CONDITIONS, study.POSES):
        # The synthetic center appearance intentionally matches the first training pose.
        region = 0 if pose < 1 else 48
        tone = [[2_800, region + i] for i in range(32)]
        before = sha256(f"synthetic {condition} {pose}".encode()).hexdigest()
        for motor, key in enumerate((*study.KEYS, "wait")):
            after = before if key == "wait" else sha256(
                f"synthetic {scene} {condition} {pose} {key}".encode()
            ).hexdigest()
            base = 192 + region + 8 * motor
            if scene == "depth_swap" and condition == "translation" and pose == 0:
                base += 64
            effect = [] if key == "wait" else [[110, base], [420, base + 2]]
            rows.append({
                "scene": scene, "condition": condition, "pose": pose, "key": key,
                "before_sha256": before, "after_sha256": after, "tonic": tone, "effect": effect,
            })
    return {"rows": rows}


class SignedPredictionTests(unittest.TestCase):
    def test_collision_uses_matched_tone_and_signed_support(self):
        table = study.stimulus_table(fixture())
        audit = study.input_audit(table)
        collisions = {(row["condition"], row["pose"], row["key"]) for row in audit if row["carrier_collision"]}
        self.assertEqual(collisions, {("translation", 0, "left"), ("translation", 0, "right")})

    def test_validation_rejects_nonmatching_initial_frames(self):
        document = fixture()
        document["rows"][0]["before_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            study.stimulus_table(document)

    def test_model_only_receives_known_training_inputs_and_bounded_probes(self):
        table = study.stimulus_table(fixture())
        job, endpoints = study.plan(table, "translation", 95411, "time_permuted")
        self.assertEqual(len(endpoints), 12)
        self.assertEqual(len(job["training"]), 32)
        self.assertEqual({row["onset"] for row in job["training"]}, {5000, 45000})
        self.assertEqual({*job["training"][0]}, {"tonic", "motor", "effect", "onset"})
        self.assertEqual({item["motor"] for item in job["training"]}, {0, 1})
        expected_effects = {study.pairs(table["baseline", "translation", pose, key]["effect"])
                            for pose in (-1, 1) for key in study.KEYS}
        self.assertEqual({study.pairs(item["effect"]) for item in job["training"]}, expected_effects)

    def test_native_reads_twelve_forks_without_after_image(self):
        table = study.stimulus_table(fixture())
        job, endpoints = study.plan(table, "translation", 95411, "chronological")
        native = study.run_native(study.BINARY, job)
        stats = study.summarize_run({"condition": "translation", "arm": "chronological",
                                     "endpoints": endpoints, "native": native}, table)
        self.assertEqual([native["cells"], native["contacts"]], [3076, 594434])
        self.assertTrue(stats["known_exact"])
        self.assertTrue(stats["held_usable"])
        self.assertTrue(all(not count for count in stats["control_outputs"].values()))
        self.assertEqual(sum(row["strict_after"] for row in stats["rows"]), 10)


if __name__ == "__main__":
    unittest.main()
