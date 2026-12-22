"""Verify the replay driver keeps the checkpoint clock and the recording inputs separate."""

import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import homeostasis_replay, journal


class HomeostasisReplayTests(unittest.TestCase):
    def test_crossed_replay_preserves_feedback_and_rejects_an_invalid_clock(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            source, stimulus, binary, output = (
                root / name for name in ("source", "recording", "ablation", "report.json")
            )
            binary.write_bytes(b"test ablation")
            source_meta = {"native": {"offset": 100, "sha256": "checkpoint"}}
            stimulus_meta = {"journal_sha256": "recording"}
            rows = [
                {"image": "frame", "end": 455_000, "executed": ["kp_2"], "blocked_motion": "kp_2"},
                {"image": "frame", "end": 505_000, "executed": []},
            ]
            active = [
                {"end": 5_050_000, "motor": [2, 1], "keys": [], "current": [0.0, 0.5], "weight_changes": 2},
                {"end": 5_100_000, "motor": [1, 0], "keys": ["kp_2"], "current": [0.0, 0.0, 1.5], "weight_changes": 4},
            ]

            def restore(folder, key, destination):
                self.assertEqual((folder, key), (stimulus, "frame"))
                self.assertTrue(destination.is_relative_to(root))
                destination.write_bytes(b"frame")

            def execute(command, *, input, **options):
                self.assertEqual(command, [binary])
                request = json.loads(input)
                if request.get("include_core_events"):
                    active[0]["core_events"] = [[13, 5_000_001]]
                    active[1]["core_events"] = []
                self.assertEqual(request["checkpoint"], str(source / "model.nvm"))
                frame = request["observations"][0]["frame"]
                self.assertEqual(request["observations"], [
                    {"frame": frame, "feedback": ["kp_2"], "blocked_motion": "kp_2"},
                    {"frame": frame, "feedback": []},
                ])
                self.assertEqual(Path(frame).read_bytes(), b"frame")
                disabled = [active[0] | {"keys": ["kp_4"]}, active[1] | {"keys": ["kp_8"]}]
                payload = {"active": active, "disabled": disabled}
                return homeostasis_replay.subprocess.CompletedProcess(command, 0, json.dumps(payload))

            with (patch.object(journal, "validated", side_effect=[source_meta, stimulus_meta] * 2),
                  patch.object(journal, "native_input", return_value=source / "model.nvm"),
                  patch.object(journal, "entries", side_effect=[iter(rows), iter(rows)]),
                  patch.object(journal, "restore_frame", side_effect=restore) as frames,
                  patch.object(homeostasis_replay.subprocess, "run", side_effect=execute)):
                trace = root / "trace.json.gz"
                homeostasis_replay.replay(source, stimulus, binary, output, windows=2, trace=trace, core_events=True)
                self.assertEqual(frames.call_count, 1)
                report = json.loads(output.read_text())
                self.assertEqual(report["trace_sha256"], journal.fingerprint(trace))
                with gzip.open(trace, "rt") as stream:
                    self.assertEqual(json.load(stream)["active"][0]["core_events"], [[13, 5_000_001]])
                self.assertEqual(report["source"], "checkpoint")
                self.assertEqual(report["stimulus_journal"], "recording")
                self.assertEqual(report["results"]["active"], [{
                    "windows": 2, "motor_active": 2, "key_output_windows": 1, "motor_spikes": 4,
                    "final_mean_current": 0.5, "final_median_current": 0.0, "weight_changes": 6,
                }])
                self.assertEqual(report["paired"], [{
                    "windows": 2, "different_key_outputs": 2, "different_nonempty_key_outputs": 1,
                }])
                active[1]["end"] = rows[1]["end"]
                with self.assertRaisesRegex(ValueError, "wrong model clock"):
                    homeostasis_replay.replay(source, stimulus, binary, output, windows=2)
                self.assertEqual(json.loads(output.read_text()), report)


    def test_pending_source_requires_an_explicit_opt_in_and_matching_native_boundary(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            model = folder / "model.nvm"
            model.write_bytes(b"checkpoint")
            log = folder / "journal.jsonl"
            log.write_text(journal.compact({"i": 0, "end": 50_000, "sent": []}) + "\n")
            manifest = {
                "protocol": "independent-desktop", "snapshot": "run123", "guest_snapshot_pending": True,
                "native": {"offset": 1, "last_sent": [], "sha256": journal.fingerprint(model)},
                "steps": 1, "observations": 1, "apps": ["continue"],
                "journal_sha256": journal.fingerprint(log), "binary": journal.fingerprint(model),
            }
            journal.store(folder / "meta.json", manifest)

            with self.assertRaisesRegex(ValueError, "incomplete or changed journal"):
                journal.validated(folder)
            pending = journal.validated(folder, allow_pending_snapshot=True)
            self.assertEqual(journal.native_input(folder, pending, observer=model), model)

            pending["native"]["offset"] = 2
            with self.assertRaisesRegex(ValueError, "saved time or action copy"):
                journal.native_input(folder, pending, observer=model)
            log.write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "incomplete or changed journal"):
                journal.validated(folder, allow_pending_snapshot=True)


if __name__ == "__main__":
    unittest.main()
