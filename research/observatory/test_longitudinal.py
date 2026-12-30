"""Exercise elapsed time, retries and chronological desktop checkpoints entirely offline."""

import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import journal
from . import longitudinal as study


class Planning(TestCase):
    def test_native_clock_and_the_six_documented_horizons(self):
        research = Path(__file__).resolve().parents[1]
        model = (research.parent / "Modell/src/model.rs").read_text()
        width = re.search(r"pub const WINDOW_US: u64 = ([0-9_]+);", model)
        self.assertEqual(study.WINDOW_US, int(width.group(1)))
        goal = (research / "SENSORY_LANGZEITFORSCHUNG_GOAL.md").read_text()
        rows = [r.split("|") for r in goal.splitlines() if re.match(r"^\| \d+ (Stunde|Tag)", r)]
        report = study.plan()
        self.assertIsNone(report["observed"])
        for level, row, blocks in zip(
            report["horizons"], rows, (6, 30, 108, 288, 576, 3312), strict=True
        ):
            self.assertEqual(level["blocks_since_previous"], blocks)
            self.assertEqual(level["windows"], int(row[2].replace(".", "")))
            self.assertEqual(level["blocks"], int(row[3].replace(".", "")))
            self.assertIsNone(level["model_time_reached"])
            self.assertEqual(level["nominal_host_seconds"], level["hours"] * 3600 * 8)

    def test_exact_threshold_uses_elapsed_neural_windows(self):
        data = study.plan({"windows": 72_000}, delay=0.1)
        first, second = data["horizons"][:2]
        self.assertTrue(first["model_time_reached"])
        self.assertEqual(first["remaining_windows"], 0)
        self.assertEqual(first["nominal_host_seconds"], 7200)
        self.assertFalse(second["model_time_reached"])
        self.assertEqual(second["remaining_windows"], 360_000)
        for delay in (-1, 0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                study.plan(delay=delay)


class Lineage(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.observer = self.root / "observer"
        self.observer.write_bytes(b"test observer")
        fingerprint = journal.fingerprint
        lookup = patch.object(
            journal, "fingerprint", side_effect=lambda file=None: fingerprint(file or self.observer)
        )
        lookup.start()
        self.addCleanup(lookup.stop)
        self.source = self.root / "source"
        self.seal(self.source, None, 10)
        self.a = self.campaign("a", self.source)
        self.b1 = self.a / "block-01"

    def campaign(self, name, source, blocks=1):
        folder = self.root / name
        folder.mkdir()
        journal.store(
            folder / "campaign.json",
            {
                "source": str(source),
                "source_hash": journal.fingerprint(source / "meta.json"),
                "state": str(self.root / "guest"),
                "blocks": blocks,
                "windows": 2,
                "delay": 0.4,
            },
        )
        return folder

    def seal(self, folder, parent, created, *, change=None):
        folder.mkdir()
        old = json.loads((parent / "meta.json").read_text()) if parent else {}
        native = old.get("native", {})
        start = native.get("offset", 71_997)
        last = native.get("last_sent", [])
        journal.store(
            folder / "header.json.gz",
            {"keys": ["a"], "offset": start, "structure_at": start, "window_us": 50_000},
        )
        (folder / "model.nvm").write_bytes(str(start + 2).encode())
        actions = [{"t": 1100, "origin": "extern", "type": "handover", "values": []}]
        rows = []
        for i in range(2):
            ts = 1200 + i * 400_000
            keys = [] if i == 0 else ["a"]
            rows.append(
                {
                    "i": i,
                    "t": ts,
                    "decided": ts + 250,
                    "start": (start + i) * 50_000 + 1,
                    "end": (start + i + 1) * 50_000,
                    "model_us": 150,
                    "keys": keys,
                    "sent": keys,
                    "executed": last,
                    "identical": True,
                    "spikes": 9,
                    "removed": 3,
                    "formed": 1,
                }
            )
            actions.append({"t": ts + 300, "origin": "neuronal", "type": "keys", "values": keys})
            if keys:
                actions.append({"t": ts + 350, "origin": "neuronal", "type": "keys", "values": []})
            last = keys
        if change:
            rows[0].update(change)
        for name, entries in (("journal", rows), ("actions", actions)):
            (folder / (name + ".jsonl")).write_text(
                "".join(journal.compact(r) + "\n" for r in entries)
            )
        journal.store(
            folder / "meta.json",
            {
                "steps": 2,
                "apps": ["continue"],
                "protocol": "independent-desktop",
                "mode": "desktop",
                "pointer": [16384, 16384],
                "snapshot": folder.name,
                "observations": 2,
                "clock": 1000,
                "config": {"verify": True},
                "created": created,
                "completed": created + 2,
                "delay": 0.4,
                "parent": str(parent) if parent else None,
                "parent_hash": journal.fingerprint(parent / "meta.json") if parent else None,
                "journal_sha256": journal.fingerprint(folder / "journal.jsonl"),
                "binary": journal.fingerprint(self.observer),
                "native": {
                    "offset": start + 2,
                    "last_sent": last,
                    "sha256": journal.fingerprint(folder / "model.nvm"),
                },
            },
        )

    def test_skip_partial_retry_and_chain_elapsed_time_across_plans(self):
        self.b1.mkdir()
        journal.store(self.b1 / "meta.json", {"completed": False})
        empty = study.progress([self.a])
        self.assertEqual((empty["status"], empty["windows"]), ("unsealed", 0))
        self.assertIsNone(empty["host"]["calendar_span_seconds"])
        self.assertIsNone(empty["host"]["model_seconds_per_calendar_second"])
        retry = self.a / "block-01-retry-1"
        self.seal(retry, self.source, 100)
        b = self.campaign("b", retry, blocks=2)
        self.seal(b / "block-01", retry, 109)
        files = {f: f.read_bytes() for f in self.root.rglob("*") if f.is_file()}
        result = study.progress([self.a, b])
        self.assertEqual(files, {f: f.read_bytes() for f in self.root.rglob("*") if f.is_file()})
        self.assertEqual(result["status"], "unsealed")
        self.assertEqual(result["source_windows"], 71_999)
        self.assertEqual(result["windows"], 4)
        self.assertEqual(result["model_elapsed_us"], 200_000)
        self.assertEqual(result["model_age_us"], 72_003 * 50_000)
        self.assertFalse(study.plan(result)["horizons"][0]["model_time_reached"])
        self.assertEqual(result["sealed_blocks"], 2)
        self.assertEqual(
            result["observations"],
            {"opportunities": 4, "active_outputs": 2, "spikes": 36, "formed": 4, "removed": 12},
        )
        self.assertEqual(
            result["host"],
            {
                "calendar_span_seconds": 11,
                "model_seconds_per_calendar_second": 0.2 / 11,
                "block_calendar_seconds": 4,
                "clock_to_last_decision_us": 800_900,
                "model_compute_us": 600,
            },
        )
        self.assertIsNone(result["guest_seconds"])
        with self.assertRaisesRegex(ValueError, "unfinished"):
            study.progress([self.a, b, b])
        self.seal(b / "block-02", b / "block-01", 115)
        self.assertEqual(study.progress([self.a, b])["status"], "sealed")
        with self.assertRaisesRegex(ValueError, "in order"):
            study.progress([self.a, self.a])

    def test_rejects_broken_chain_changed_model_and_mismatched_environment(self):
        self.seal(self.b1, self.source, 100)
        meta = self.b1 / "meta.json"
        saved = json.loads(meta.read_text())
        for edit in (
            {"parent_hash": "bad"},
            {"delay": 0.8},
            {"new_environment": True},
            {"completed": 99},
        ):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                journal.store(meta, saved | edit)
                study.progress([self.a])
        journal.store(meta, saved)
        (self.b1 / "model.nvm").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checkpoint changed"):
            study.progress([self.a])
        journal.store(self.source / "meta.json", {})
        with self.assertRaisesRegex(ValueError, "changed campaign source"):
            study.progress([self.a])

    def test_visual_stop_counts_only_seen_windows_and_terminates_the_line(self):
        from . import visual_events
        from .test_visual_events import run

        reference = self.root / "pattern"
        image = run(reference, [(1, 1)])[0]["image"]
        sample = visual_events.marker("limit", reference, 0, (1, 1, 3, 3))
        markers = {"limit": sample.reference | {"directory": str(reference)}}
        meta = journal.validated(self.source)
        journal.store(self.source / "meta.json", meta | {"stop_markers": markers})
        campaign = self.campaign("limited", self.source, blocks=3)
        plan = campaign / "campaign.json"
        journal.store(plan, json.loads(plan.read_text()) | {"windows": 5})
        block = campaign / "block-01"
        self.seal(block, self.source, 30)
        (block / "frames").mkdir()
        frame = Path("frames", image + ".png")
        (block / frame).write_bytes((reference / frame).read_bytes())
        current = journal.validated(block)
        current.update(
            steps=5,
            stop_markers=markers,
            snapshot=None,
            stop={"index": 2, "marker": "limit", "t": 430000, "frame": image},
        )
        journal.store(block / "meta.json", current)
        prefix = study.progress([campaign])
        self.assertEqual((prefix["status"], prefix["windows"]), ("visual_stop", 2))
        with self.assertRaisesRegex(ValueError, "stop marker"):
            study.progress([campaign, campaign])

    def test_rejects_inner_clock_gaps_and_missing_twin_or_action_feedback(self):
        for i, edit in enumerate(
            (
                {"start": 77},
                {"end": 4},
                {"identical": False},
                {"executed": []},
                {"model_us": -1},
                {"t": 1199, "decided": 1101},
            )
        ):
            folder = self.campaign(f"test{i}", self.source)
            self.seal(folder / "block-01", self.source, 100, change=edit)
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                study.progress([folder])
