"""Temporal input matching, orientation and calibration tests."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from unittest import TestCase
from unittest.mock import call, patch

import numpy as np

from . import intrinsic_exposure as x


class ExposureTests(TestCase):
    def test_published_controls_and_original_model_identities(self):
        root = Path(__file__).parent
        with gzip.open(root / "intrinsic-results.json.gz") as stream:
            original = json.load(stream)["pilot"]["probe"]
        with gzip.open(root / "intrinsic-duration.json.gz") as stream:
            duration = json.load(stream)
            later = duration[1]["probe"]
        with gzip.open(root / "intrinsic-exposure.json.gz") as stream:
            first = json.load(stream)
        with gzip.open(root / "intrinsic-exposure-30.json.gz") as stream:
            second = json.load(stream)
        self.assertEqual(second["offset"], x.LATER)
        self.assertIs(second["repeat_panel"], True)
        self.assertEqual(second["additional_model_seconds"], 1800)
        self.assertEqual(second["source"]["binary"], first["source"]["binary"])
        self.assertEqual(second["source"]["panel_sha256"], first["source"]["panel_sha256"])
        self.assertGreater(second["source"]["timing"]["collection_seconds"], 0)
        for key in ("H_vs_C", "G_vs_H"):
            contrasts = second["later_controls"][key]
            self.assertEqual(contrasts["original"], later["gains"][key]["sequence"])
            self.assertEqual(contrasts["clamped"], second["clamped_gains"][key]["repetition"])
            self.assertEqual(
                contrasts["clamped_vs_gap"]["delta"],
                contrasts["clamped"]["delta"] - contrasts["gap"]["delta"],
            )
        self.verify_controls(first, original)
        self.verify_controls(second, later)
        hourly = root / "intrinsic-exposure-60.json.gz"
        with gzip.open(hourly) as stream:
            third = json.load(stream)
        self.assertEqual(third["offset"], x.HOUR)
        self.assertEqual(third["additional_model_seconds"], 3600)
        self.assertIs(third["repeat_panel"], True)
        self.assertEqual(third["source"]["binary"], first["source"]["binary"])
        self.assertEqual(third["source"]["panel_sha256"], first["source"]["panel_sha256"])
        self.verify_controls(third, duration[4]["probe"])
        for key in ("H_vs_C", "G_vs_H"):
            contrast = third["later_controls"][key]
            self.assertEqual(contrast["original"], duration[4]["probe"]["gains"][key]["sequence"])
            self.assertEqual(contrast["clamped"], third["clamped_gains"][key]["repetition"])
        # G vs C is an additional camera control outside the original contrast list.
        for mode in x.MODES:
            scores = {a: third["arms"][a][mode]["repetition"]["core"]["correct"] for a in "GC"}
            self.assertEqual(
                third["later_controls"]["G_vs_C"][mode]["delta"], scores["G"] - scores["C"]
            )

    def test_hourly_observation_uses_segment_seven_feedback(self):
        root = Path("recording")
        folders = [root / "guarded" / f"segment-{i:04d}" for i in range(1, 7)]
        last = Path("paired/guarded/segment-0001")
        meta = [{"native": {"last_sent": [i]}} for i in range(1, 8)]
        with patch.object(
            x,
            "sealed_input",
            side_effect=[(folders[4], meta[4]), (folders[5], meta[5]), (last, meta[6])],
        ) as inspect:
            self.assertEqual(x.checkpoints(root, meta[:4], x.OFFSET, None), meta[:2])
            self.assertEqual(x.checkpoints(root, meta[:4], x.LATER, None), meta[2:4])
            parent, child = x.checkpoints(root, meta[:4], x.HOUR, last)
            self.assertIs(parent, meta[5])
            self.assertIs(child, meta[6])
            self.assertEqual(
                inspect.call_args_list,
                [call(root, i, folders[i - 2], meta[i - 2], last) for i in (5, 6, 7)],
            )
        for earlier in (x.OFFSET, x.LATER):
            with self.assertRaisesRegex(ValueError, "one-hour"):
                x.collect(root, 1, earlier, last)

    def test_hourly_paths_and_time_are_independent(self):
        self.assertEqual(x.HOUR, 74853)
        self.assertEqual(x.paths(x.HOUR), (x.OUT / "raw-60", x.OUT / "exposure-60.json.gz"))
        paths = {p for offset in (x.OFFSET, x.LATER, x.HOUR) for p in x.paths(offset)}
        self.assertEqual(len(paths), 6)
        baseline = {mode: {"repetition": [[1, 1]] * 24} for mode in x.MODES}
        predictions = {arm: baseline for arm in "CGH"}
        self.assertEqual(x.repeat_metadata(x.OFFSET, predictions), {})
        for offset, seconds in ((x.LATER, 1800), (x.HOUR, 3600)):
            metadata = x.repeat_metadata(offset, predictions)
            self.assertEqual(metadata["additional_model_seconds"], seconds)
            self.assertIs(metadata["repeat_panel"], True)
            self.assertEqual(metadata["later_controls"], x.later_controls(predictions))

    def test_change_in_arm_contrast_respects_image_pairing(self):
        baseline = {mode: {"repetition": [[1, 1]] * 24} for mode in x.MODES}
        changed = {
            **baseline,
            "gap": {"repetition": [[2, 0]] * 24},
            "clamped": {"repetition": [[0, 2]] * 24},
        }
        got = x.later_controls({"C": baseline, "G": baseline, "H": changed})["H_vs_C"]
        self.assertEqual(got["gap"]["delta"], 48)
        self.assertEqual(got["clamped"]["delta"], -48)
        self.assertEqual(got["clamped_vs_gap"]["delta"], -96)
        self.assertEqual(got["clamped_vs_gap"]["worse"], 24)

    def verify_controls(self, data, original):
        self.assertEqual(data["offset"], original["offset"])
        self.assertEqual(data["models"], original["models"])
        self.assertEqual(
            data["source"]["reference_sha256"],
            sha256(x.journal.compact(original).encode()).hexdigest(),
        )
        self.assertEqual(data["source"]["panel_sha256"], original["panel_sha256"])
        self.assertEqual(set(data["arms"]), set(x.pilot.ARMS))
        for arm, result in data["arms"].items():
            old = original["arms"][arm]["sequence"][0]
            for name, value in result["original"]["repetition"].items():
                self.assertEqual(value, old[name])
            self.assertEqual(result["clamped"]["all_different"], [0, 0, 0])
            self.assertEqual(result["gap"]["all_different"], [144, 144, 144])
            for measure in ("repetition", "previous"):
                effect = result["clamped_vs_gap"][measure]
                self.assertEqual(
                    effect["delta"],
                    result["clamped"][measure]["core"]["correct"]
                    - result["gap"][measure]["core"]["correct"],
                )

    def test_incoming_order_and_gray_orientation(self):
        data = np.arange(2 * 3 * 2).reshape(2, 3, 2, 1)
        repeat, gray = x.ordered(data, np.array([True, False]))
        self.assertEqual(repeat[..., 0].tolist(), [[[0, 1], [3, 2]], [[6, 7], [9, 8]]])
        self.assertEqual(gray[..., 0].tolist(), [[4, 5], [11, 10]])
        self.assertEqual(data[1, 2, :, 0].tolist(), [10, 11])

    def test_gray_signal_is_classified_from_calibration_only(self):
        vectors = np.zeros((48, 2, 1), dtype=np.int64)
        vectors[:24, 0] = 8
        vectors[24:, 1] = 9
        self.assertEqual(x.prior_score(vectors)[0]["correct"], 0)
        self.assertEqual(x.prior_score(vectors * 0)[0]["correct"], 24)

    def test_every_clamped_pulse_and_time_must_match(self):
        pairs = []
        for i in range(48):
            start = (x.OFFSET + 2 * i + 3) * 50_000 + 2
            row = {"start": start, "end": start + 49_999}
            pair = {
                "clamped": [{"different": [False] * 3, "rows": [row, row.copy()]} for _ in range(3)]
            }
            pairs.append(pair)
        self.assertEqual(x.check(pairs, "clamped")["all_different"], [0, 0, 0])
        self.assertNotEqual(x.paths(x.OFFSET), x.paths(x.LATER))
        with self.assertRaisesRegex(ValueError, "second window"):
            x.check(pairs, "clamped", x.LATER)
        for i in range(3):
            bits = pairs[0]["clamped"][i]["different"]
            bits[i] = True
            with self.assertRaisesRegex(ValueError, "external input"):
                x.check(pairs, "clamped")
            bits[i] = False
        with self.assertRaisesRegex(ValueError, "second window"):
            pairs[-1]["clamped"][-1]["rows"][1]["start"] -= 1
            x.check(pairs, "clamped")
