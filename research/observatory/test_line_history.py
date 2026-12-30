"""Reproduce the passive analysis on a small synthetic sealed chain."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image

from . import journal, live, open_followup, open_line
from . import line_history as history


def archive(root):
    source = root / "carried"
    segment = root / "guarded" / "segment-0001"
    observer = root / "bin" / "observe"
    observer.parent.mkdir()
    observer.write_bytes(b"fixture")
    source.mkdir()
    (segment / "frames").mkdir(parents=True)
    (source / "model.nvm").write_bytes(b"initial")
    (segment / "model.nvm").write_bytes(b"later")
    source_log = source / "journal.jsonl"
    source_log.write_text(json.dumps({"i": 0, "sent": [], "end": 50000}))
    old = {
        "steps": 1,
        "apps": ["continue"],
        "completed": 1,
        "observations": 1,
        "native": {
            "sha256": journal.fingerprint(source / "model.nvm"),
            "offset": 1,
            "last_sent": [],
        },
        "binary": journal.fingerprint(observer),
        "journal_sha256": journal.fingerprint(source_log),
        "config": {"verify": True, "plastic": True},
        "mode": "desktop-peak",
        "iso": "fixture",
        "display_awake": "fixture",
    }
    journal.store(source / "meta.json", old)
    camera = root / "private.ppm"
    Image.new("RGB", (32, 32), "red").save(camera)
    image = journal.save_frame(segment, camera)
    keys = sorted(live.MODIFIERS) + [f"private-{i}" for i in range(97)]
    header = {
        "keys": keys,
        "window_us": 50000,
        "offset": 1,
        "structure_at": 1,
        "initial": {"synapses": 0, "routes": [[0, 0, 0.0]] * 121},
    }
    journal.store(segment / "header.json.gz", header)
    pending = []
    count = 6 * history.BIN
    with (segment / "journal.jsonl").open("w") as stream:
        for i in range(count):
            phase = i // history.BIN
            candidate = [keys[-1 - (i % 2)]]
            sent = [] if phase == 2 else candidate
            row = {
                "i": i,
                "identical": True,
                "phase": phase,
                "app": open_line.APPS[phase],
                "start": (i + 1) * 50000 + 1,
                "end": (i + 2) * 50000,
                "regions": [[1]] * 11,
                "spikes": 11,
                "motor": [1] * 105,
                "keys": candidate,
                "sent": sent,
                "executed": pending,
                "image": image,
                "movement": 0.1,
                "formed": 0,
                "removed": 0,
                "synapses": 0,
                "structure": False,
            }
            print(json.dumps(row), file=stream)
            pending = sent
    meta = old | {
        "steps": history.BIN,
        "apps": list(open_line.APPS),
        "observations": count,
        "created": 2,
        "completed": 3,
        "parent": str(source),
        "parent_hash": journal.fingerprint(source / "meta.json"),
        "new_environment": True,
        "carried_model": old["native"]["sha256"],
        "snapshot": "private-name",
        "rest_phases": [2],
        "guest_returns": [],
        "return_marker": {"directory": "private-directory"},
        "journal_sha256": journal.fingerprint(segment / "journal.jsonl"),
        "native": {
            "offset": count + 1,
            "last_sent": pending,
            "sha256": journal.fingerprint(segment / "model.nvm"),
        },
    }
    journal.store(segment / "meta.json", meta)
    journal.store(
        segment / "sync.json",
        {
            "journal": meta["journal_sha256"],
            "model": meta["native"]["sha256"],
            "windows": count,
            "delivered": count - history.BIN,
            "rest": history.BIN,
            "withheld": history.BIN,
            "camera_us": 50000,
            "repeated": 0,
        },
    )
    journal.store(
        segment.parent / "segment-0001-summary.json",
        {
            "offset": count + 1,
            "phases": [
                {
                    "windows": history.BIN,
                    "formed": 0,
                    "removed": 0,
                    "blocked": 0,
                    "sent": 0 if i == 2 else history.BIN,
                }
                for i in range(6)
            ],
        },
    )
    return segment, meta, image


class LineTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_exact_entropy_clock_boundaries_motor_isolation_and_privacy(self):
        segment, _, image = archive(self.root)
        (segment.parent / "segment-0002").mkdir()
        out = history.report(self.root)
        self.assertEqual(out["observed_seconds"], 15)
        for private in (str(self.root), "private", image, "thunar"):
            self.assertNotIn(private, json.dumps(out, allow_nan=False))
        (block,) = out["segments"]
        self.assertIsNone(block["probes"])
        self.assertEqual(block["active"]["eligible_pairs"], 245)
        self.assertEqual(block["active"]["bits"], 1)
        self.assertEqual(block["active"]["within_bin"]["repeats"], 0)
        self.assertEqual(
            block["active"]["within_bin"]["expected_repeats_shuffled_within_bins"], 120.0
        )
        self.assertEqual(block["isolated"]["delivered"], 0)
        self.assertEqual(block["isolated"]["candidates"], 50)
        self.assertEqual(block["phases"][2]["longest_identical_frames"], 50)
        self.assertEqual(len(history.complete_bins(list(range(125)))), 2)

    def test_invalid_parent_and_guest_evidence(self):
        segment, meta, image = archive(self.root)
        (segment / "frames" / (image + ".png")).write_bytes(b"bad")
        with self.assertRaises(OSError):
            history.report(self.root)
        meta["parent_hash"] = "changed"
        journal.store(segment / "meta.json", meta)
        with self.assertRaisesRegex(ValueError, "lineage"):
            history.report(self.root)
        (segment / "model.nvm").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checkpoint changed"):
            history.report(self.root)

    def test_incomplete_and_inconsistent_seals(self):
        segment, _, _ = archive(self.root)
        seal = segment.parent / "segment-0001-summary.json"
        data = history.read(seal)
        data["phases"][2]["sent"] = 1
        journal.store(seal, data)
        with self.assertRaisesRegex(ValueError, "segment seal"):
            history.report(self.root)
        seal.rename(segment.parent / "segment-0002-summary.json")
        with self.assertRaisesRegex(ValueError, "gap"):
            history.report(self.root)

    def test_horizon_censoring_and_cross_boundary_removal(self):
        contacts = history.Contacts()
        contacts.begin(10)
        contacts.update(
            {"end": 50000, "formed": 1, "removed": 1, "synapses": 10},
            {"growth": [[7, 1, 2]], "pruned": [1]},
        )
        contacts.begin(10)
        contacts.update(
            {"end": 101 * 50000, "formed": 1, "removed": 1, "synapses": 10},
            {"growth": [[8, 1, 2]], "pruned": [7]},
        )
        out = contacts.summarize(110)
        self.assertEqual(out["lost_from_initial"], 1)
        self.assertEqual(out["retained_new"], 1)
        self.assertEqual(out["cohorts"][0]["lost_within_horizon"], 1)
        self.assertEqual(out["cohorts"][1]["eligible"], 0)
        with self.assertRaisesRegex(ValueError, "across checkpoints"):
            contacts.begin(9)

    def test_probe_recomputed_and_linked(self):
        _, meta, _ = archive(self.root)
        arms = []
        for dose in open_followup.DURATIONS:
            rows = [
                {
                    "i": i,
                    "pruned": [1] if i == 21 and dose == 6 else [],
                    "formed": 0,
                    "action": False,
                    "visual": 0,
                }
                for i in range(40)
            ]
            arms.append(open_followup.evaluate(rows, dose))
        trial = open_followup.compare(arms)
        probe = {
            "phases": {"thunar": trial, "mousepad": trial},
            "model": meta["native"]["sha256"],
            "offset": meta["native"]["offset"],
            "journal": meta["journal_sha256"],
            "binary": meta["binary"],
        }
        path = self.root / "probe.json"
        journal.store(path, probe)
        self.assertTrue(history.probe(path, meta)[0]["prediction"])
        trial["prediction"] = False
        journal.store(path, probe)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            history.probe(path, meta)
        probe["model"] = "changed"
        journal.store(path, probe)
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            history.probe(path, meta)
