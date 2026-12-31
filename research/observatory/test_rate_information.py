"""Integrity checks for the held-out rate-correction readout."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image, ImageChops

from . import journal
from . import rate_information as r
from .live import MODIFIERS


class RateInformationTests(TestCase):
    def test_frozen_copies_must_be_identical_and_unmodified(self):
        response = {"active": {"windows": [1]}, "off": {"windows": [1]}}
        pair = {"history": [0, 0], "responses": [response, response]}
        result = {"pairs": [pair] * 48}
        r.check_frozen(result)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            r.check_frozen({"pairs": [pair] * 47})
        pair["history"][1] = 4
        with self.assertRaisesRegex(ValueError, "changing"):
            r.check_frozen(result)
        pair["history"][1] = 0
        response["off"]["windows"][0] = 2
        with self.assertRaisesRegex(ValueError, "unequal"):
            r.check_frozen(result)

    def test_exclude_both_orientations_of_prior_and_repeated_pairs(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "frames").mkdir()
            rows = []
            for i in range(13):
                for sign in (0, 1):
                    im = Image.new("RGB", (16, 16), (i + 1, 0, sign))
                    im.paste("white", (8 * sign, 0, 8 * (sign + 1), 16))
                    key = r.frame_hash(im)
                    im.save(folder / "frames" / f"{key}.png")
                    rows.append({"i": i * 100 + 10 * sign, "image": key, "phase": 0})
                    if not i and not sign:
                        prior = r.swapped_hash(im)
                        self.assertEqual(prior, r.frame_hash(ImageChops.offset(im, 8, 0)))
            pairs = r.holdout(folder, rows, {prior})
            self.assertEqual(len(pairs), 24)
            self.assertNotIn(rows[0]["image"], {x[2] for x in pairs})
            self.assertEqual(sum(d > 0 for _, d, _ in pairs), 12)
            with self.assertRaisesRegex(ValueError, "insufficient"):
                r.holdout(folder, rows[:24], {prior})

    def test_orientation_before_training_and_testing(self):
        def response(n):
            return {"active": {"windows": [{"core": [n] * 256}]}}

        pairs = [{"responses": [response(i), response(-i)]} for i in range(1, 49)]
        panel = {"images": [[i, 12 if i % 2 == 0 else -12] for i in range(48)]}
        train, test = r.core_readout({"pairs": pairs}, panel, "active")
        self.assertEqual(train[0, :, 0].tolist(), [1, -1])
        self.assertEqual(test[-1, :, 0].tolist(), [-48, 48])
        self.assertEqual(test[0, :, 0].tolist(), [25, -25])

    def test_incomplete_or_changed_replay_manifest(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            model = {
                "journal_sha256": "journal",
                "framework_revision": "build",
                "native": {"offset": 14853},
            }
            source = {"native": {"sha256": "initial"}}
            hashes = {}
            for arm in r.ARMS:
                (folder / arm).mkdir()
                path = folder / arm / "model.nvm"
                path.write_bytes(arm.encode())
                hashes[arm] = journal.fingerprint(path)
            model["native"]["sha256"] = hashes["intact"]
            summary = {
                "journal": "journal",
                "framework": "build",
                "source": "initial",
                "from": 2853,
                "expected": hashes["intact"],
                "offset": 14853,
                "hashes": hashes,
            }
            (folder / "summary.json").write_text(json.dumps(summary))
            self.assertEqual(r.verify_models(folder, model, source, 14853), hashes)
            with self.assertRaisesRegex(ValueError, "unmatched"):
                r.verify_models(folder, model, source, 26853)
            (folder / "sham" / "model.nvm").write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "changed"):
                r.verify_models(folder, model, source, 14853)
            hashes["intact"] = hashes["corrected"]
            (folder / "summary.json").write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "unmatched"):
                r.verify_models(folder, model, source, 14853)

    def test_inverted_representation_is_decodable_but_does_not_transfer(self):
        layout = sorted(MODIFIERS) + [str(i) for i in range(105 - len(MODIFIERS))]
        panel = {
            "images": [[i, 12] for i in range(48)],
            "groups": [list(range(i * 64, (i + 1) * 64)) for i in range(4)],
            "framework": "test",
        }

        def branch(invert):
            def response(i, side):
                trace = {
                    "transfer": [0] * 4,
                    "windows": [
                        {
                            "end": (14853 + 2 * (i + 1) + lag + 1) * 50000,
                            "core": [side ^ invert] * 256,
                            "visual": [side] * 256,
                            "motor": [0] * 105,
                            "keys": [],
                            "changes": 0,
                            "copies": 0,
                            "formed": 0,
                            "removed": 0,
                            "arrivals": 0,
                            "pulses": 0,
                            "last_input_us": None,
                        }
                        for lag in range(5)
                    ],
                }
                return {"active": trace, "off": trace}

            pairs = [
                {"responses": [response(i, 1), response(i, 0)], "history": [0, 0]}
                for i in range(48)
            ]
            return {"layout": layout, "framework": "test", "pairs": pairs}

        raws = {arm: branch(int(arm == "corrected")) for arm in r.ARMS}
        result = r.comparison(raws, panel, 14853)
        active = result["background"]["active"]
        row = active["arms"]["corrected"]
        self.assertEqual(row["cue"]["core_pattern"]["correct"], 48)
        self.assertEqual(row["sham_calibrated_core"]["correct"], 0)
        self.assertEqual(active["corrected_vs_sham"]["delta"], 0)
        raws["corrected"]["pairs"][0]["responses"][0]["active"]["windows"][0]["visual"][1] = 9
        with self.assertRaisesRegex(ValueError, "unmatched sensory"):
            r.comparison(raws, panel, 14853)
