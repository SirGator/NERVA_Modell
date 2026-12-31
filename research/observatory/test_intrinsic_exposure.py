"""Temporal input matching, orientation and calibration tests."""

import gzip
import json
from pathlib import Path
from unittest import TestCase

import numpy as np

from . import intrinsic_exposure as x


class ExposureTests(TestCase):
    def test_published_controls_and_original_model_identities(self):
        root = Path(__file__).parent
        with gzip.open(root / "intrinsic-exposure.json.gz") as stream:
            data = json.load(stream)
        with gzip.open(root / "intrinsic-results.json.gz") as stream:
            original = json.load(stream)["pilot"]["probe"]
        self.assertEqual(data["models"], original["models"])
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
        for i in range(3):
            bits = pairs[0]["clamped"][i]["different"]
            bits[i] = True
            with self.assertRaisesRegex(ValueError, "external input"):
                x.check(pairs, "clamped")
            bits[i] = False
        with self.assertRaisesRegex(ValueError, "second window"):
            pairs[-1]["clamped"][-1]["rows"][1]["start"] -= 1
            x.check(pairs, "clamped")
