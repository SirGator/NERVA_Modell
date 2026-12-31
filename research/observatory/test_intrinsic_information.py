"""Temporal pairing, label leakage and archive-integrity tests."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from . import intrinsic_information as probe


class SequenceTests(TestCase):
    def test_same_last_frame_pairs_are_balanced_at_each_position(self):
        pair = [
            {
                "successors": [
                    [{"core": [first, last, int(first == last)] + [0] * 253}] for last in (0, 1)
                ]
            }
            for first in (0, 1)
        ]
        values = probe.relation_vectors([pair] * 48, "core", 0)
        self.assertEqual(values[0, :, :, :2].tolist(), [[[0, 0], [1, 0]], [[1, 1], [0, 1]]])
        for index in range(2):
            scores, _ = probe.repeated_scores(values[..., index : index + 1])
            self.assertEqual(scores["correct"], 48)
        scores, grouped = probe.repeated_scores(values[..., 2:3])
        self.assertEqual(scores["correct"], 96)
        self.assertEqual(scores["swap_tail"], round(2 / 2**24, 10))
        self.assertEqual(grouped, [[2, 0]] * 24)

    def test_holdout_cannot_retrain_readout(self):
        data = np.zeros((48, 2, 2, 1), dtype=np.int64)
        data[:24, :, 0] = 1
        data[24:, :, 1] = 2
        scores, grouped = probe.repeated_scores(data)
        self.assertEqual(scores["correct"], 0)
        self.assertEqual(grouped, [[0, 2]] * 24)

    def test_differential_contrast_counts_four_responses_as_one_image(self):
        original = {"brightness": [[0, 0]] * 24, "sequence": [[0, 2]] * 24}
        changed = {"brightness": [[1, 0]] * 24, "sequence": [[2, 0]] * 24}
        branches = {"C": ({}, original, "equal"), "E": ({}, changed, "equal")}
        comparison = probe.aggregate(branches)["gains"]["E_vs_C"]
        self.assertEqual(comparison["brightness"]["delta"], 24)
        self.assertEqual(comparison["sequence"]["delta"], 96)
        self.assertEqual(comparison["sequence"]["better"], 24)
        self.assertEqual(comparison["sequence"]["swap_tail"], round(2 / 2**24, 10))
        branches["C"] = ({}, original, "different")
        with self.assertRaisesRegex(ValueError, "different sensory"):
            probe.aggregate(branches)

    def test_first_response_and_clock_are_checked_against_independent_probe(self):
        def sample(t):
            return {
                "end": t * 50_000,
                "input_hash": t,
                "last_input_us": None,
                "pulses": 0,
                "arrivals": 0,
                "core": [1],
                "visual": [0],
                "motor": [0],
            }

        inputs = {"framework": "x", "background": [1] * 96, "pairs": []}
        single = {"framework": "x", "pairs": []}
        for i in range(48):
            t = 1000 + 2 * i + 3
            trace = [sample(t + n) for n in (1, 2, 3)]
            inputs["pairs"].append([{"first": sample(t), "successors": [trace, trace]}] * 2)
            single["pairs"].append({"responses": [{"active": {"windows": [sample(t)]}}] * 2})
        signature = probe.check_order(inputs, single, 1000)
        inputs["pairs"][1][0]["successors"][0][0]["input_hash"] += 1
        self.assertNotEqual(probe.check_order(inputs, single, 1000), signature)
        inputs["pairs"][0][0]["first"]["core"][0] += 1
        with self.assertRaisesRegex(ValueError, "first window"):
            probe.check_order(inputs, single, 1000)
        with self.assertRaisesRegex(ValueError, "probe time"):
            probe.check_order(
                inputs | {"pairs": [inputs["pairs"][1]] * 48},
                single | {"pairs": [single["pairs"][1]] * 48},
                1000,
            )

    def test_fresh_feedback_is_last_executed_output_not_current_proposal(self):
        archived = {"native": {"offset": 14853}}
        rows = ({"i": i, "sent": [str(i)], "blocked_motion": "left"} for i in range(12000))
        with patch.object(probe.journal, "entries", return_value=rows):
            result = probe.pending(Path("unused"), archived, 1000)
        self.assertEqual(result["last_sent"], ["999"])
        self.assertEqual(result["last_blocked_motion"], "left")
        self.assertIs(probe.pending(None, archived, 14853), archived["native"])

    def test_model_and_framework_hashes_are_not_interchangeable(self):
        with TemporaryDirectory() as work:
            path = Path(work)
            hashes = {}
            for name in probe.ARMS:
                (path / name).mkdir()
                model = path / name / "model.nvm"
                model.write_bytes(name.encode())
                hashes[name] = probe.journal.fingerprint(model)
            manifest = {
                "hashes": hashes,
                "journal": "archive",
                "offset": 1000,
                "seed": 33025,
                "from": 0,
                "source": None,
                "expected": None,
                "framework": probe.WRITER,
                "recorded_framework": probe.REVISION,
            }
            meta = {"framework_revision": probe.REVISION, "journal_sha256": "archive"}
            (path / "summary.json").write_text(json.dumps(manifest))
            self.assertEqual(probe.verify_models(path, {}, meta, 1000), manifest)
            model.write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "model differs"):
                probe.verify_models(path, {}, meta, 1000)
            manifest["framework"] = probe.REVISION
            (path / "summary.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "unmatched"):
                probe.verify_models(path, {}, meta, 1000)

    def test_native_policy_and_seed_specific_membership(self):
        groups = [list(range(i * 64, i * 64 + 64)) for i in range(4)]
        panel = {"seed": 33025, "groups": groups}
        policy = {"pair": False, "development": False, "rate_us": None, "visual_release": 1024}
        order = panel | {"source_policy": policy}
        probe.check_native(order, "C", panel)
        for arm in ("H", "A", "B", "Cplain"):
            with self.assertRaisesRegex(ValueError, "policy"):
                probe.check_native(order, arm, panel)
        for change in ({"seed": 33024}, {"groups": groups[::-1]}):
            with self.assertRaisesRegex(ValueError, "membership"):
                probe.check_native(order, "C", panel | change)
