"""Simulate guest frames, input devices and native checkpoints entirely offline."""

import json
import unittest
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch

from PIL import Image

from . import journal, live
from .test_visual_events import run as frames


class GuestReturnTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.ref = self.state / "ref"
        self.output = self.state / "run"
        rows = frames(self.ref, [None] * 23 + [(2, 2)])
        self.login = rows[23]["image"]
        self.clear = rows[0]["image"]
        self.args = live.argument_parser().parse_args(
            [
                str(self.state),
                str(self.output),
                "--mode",
                "desktop-peak",
                "--carry-model",
                str(self.ref),
                "--steps",
                "1",
                "--checkpoint",
                "--decision-frames-only",
                "--apps",
                "thunar",
                "continue",
                "continue",
                "--rest-phase",
                "2",
                "--return-guest-marker",
                str(self.ref),
                "23",
                "2",
                "2",
                "4",
                "4",
            ]
        )
        config = live.model_settings(self.args, None)
        config.update(keyboard="full", split_desktop_motor=True, desktop_direction_regulation=True)
        self.old = journal.validated(self.ref)
        self.old.update(
            config=config,
            mode="desktop-peak",
            snapshot="previous",
            iso="debian",
            display_awake="awake",
            native={
                "offset": 24,
                "last_sent": ["kp_2"],
                "last_blocked_motion": "kp_2",
                "sha256": "model",
            },
        )
        journal.store(self.ref / "meta.json", self.old)
        (self.state / "machine.qcow2").touch()
        (self.state / "iso.sha256").write_text("debian")
        (self.state / "display-awake.sha256").write_text("awake")
        self.device = Mock(pointer=[401, 903])
        self.queries = []
        self.keys = sorted(live.MODIFIERS) + ["kp_2"] + [str(i) for i in range(96)]

    def simulate(self, images):
        images = iter(images)
        header = {"offset": 24, "structure_at": 24, "keys": self.keys}
        self.device.direction.return_value = True

        def dump(stream, command, filename):
            self.assertEqual(command, "screendump")
            journal.restore_frame(self.ref, next(images), Path(filename))

        def query(data):
            with Image.open(data["frame"]) as image:
                self.assertEqual(image.getpixel((2, 2)), (230, 230, 230))
            self.queries.append(data)
            row = dict.fromkeys(
                [
                    "start",
                    "end",
                    "model_us",
                    "spikes",
                    "active",
                    "synapses",
                    "increase",
                    "decrease",
                    "movement",
                    "inhibitory",
                    "regions",
                    "homeostasis",
                    "copies",
                    "feedback",
                ],
                0,
            )
            row.update(keys=["kp_2"], motor=[1] * 105, growth=[], pruned=[], structure=None)
            return row

        fingerprint = journal.fingerprint

        def digest(file=None):
            return fingerprint(file) if file else "binary"

        (self.ref / "model.nvm").touch()

        def process(config, **options):
            options["save_model"].touch()
            return nullcontext((header, query, 0))

        with (
            patch.object(live.os, "umask"),
            patch.object(journal, "fingerprint", side_effect=digest),
            patch.object(journal, "native_input", return_value=self.ref / "model.nvm"),
            patch.object(journal, "process", side_effect=process),
            patch.object(live, "versions", return_value={}),
            patch.object(live, "session", return_value=nullcontext("stream")),
            patch.object(live, "request", side_effect=dump),
            patch.object(live, "Device", return_value=self.device),
            patch.object(live.classroom, "check_device", return_value=[]),
            patch.object(live, "Resources") as resources,
            patch.object(live, "snapshot") as snapshot,
            patch.object(live.time, "sleep"),
        ):
            resources.return_value.read.return_value = {}
            live.run(self.args)
        return snapshot

    def test_guest_returns_before_launcher_and_query_preserve_feedback(self):
        snapshot = self.simulate(
            [self.login, self.clear, self.clear, self.login, self.clear, self.clear]
        )
        self.assertEqual(snapshot.call_args_list[:3], [call("stream", name="desktop")] * 3)
        self.assertEqual(
            self.device.move.call_args_list, [call(401, 903, "extern", absolute=True)] * 2
        )
        self.device.launch.assert_called_once_with("thunar")
        self.assertEqual(len(self.queries), 3)
        self.assertTrue(
            all(q["feedback"] == ["kp_2"] and q["blocked_motion"] == "kp_2" for q in self.queries)
        )
        meta = journal.validated(self.output)
        self.assertEqual(meta["native"]["offset"], 27)
        self.assertEqual(meta["native"]["last_sent"], [])
        self.assertEqual(meta["return_marker"]["index"], 23)
        actions = [json.loads(s) for s in (self.output / "actions.jsonl").read_text().splitlines()]
        self.assertEqual([a["type"] for a in actions], ["guest-return", "open", "guest-return"])
        self.assertEqual(
            meta["guest_returns"],
            [{"index": a["values"][0], "image": self.login, "t": a["t"]} for a in actions[::2]],
        )
        self.assertEqual([a["values"] for a in actions[::2]], [[0], [1]])
        journal.restore_frame(self.output, self.login, self.state / "evidence.ppm")
        self.assertEqual([row["image"] for row in journal.entries(self.output)], [self.clear] * 3)

    def test_persistent_marker_blocks_launcher_and_observer(self):
        self.args.resume, self.args.carry_model = self.ref, None
        with self.assertRaisesRegex(ValueError, "still visible"):
            self.simulate([self.login, self.login])
        self.assertFalse(self.queries)
        self.device.launch.assert_not_called()
        self.device.set_keys.assert_not_called()
        self.assertFalse((self.output / "journal.jsonl").read_bytes())

    def test_persistent_marker_after_launcher_blocks_first_step(self):
        with self.assertRaisesRegex(ValueError, "still visible"):
            self.simulate([self.clear, self.login, self.login])
        self.device.launch.assert_called_once_with("thunar")
        self.device.set_keys.assert_not_called()
        self.assertFalse(self.queries)

    def test_guard_scope_and_corrupt_reference(self):
        for key, value in (
            ("independent_desktop", True),
            ("task", "x"),
            ("mode", "tap"),
            ("rest_phase", []),
            ("checkpoint", False),
            ("apps", None),
            ("social", "x"),
            ("frozen", True),
            ("return_guest_marker", self.args.return_guest_marker * 2),
        ):
            with (
                self.subTest(key=key),
                patch.object(self.args, key, value),
                self.assertRaises(ValueError),
            ):
                live.guest_marker(self.args, self.old, self.state, "debian", "awake")
        for iso, awake in (("other", "awake"), ("debian", "other"), ("debian", None)):
            with self.assertRaises(ValueError):
                live.guest_marker(self.args, self.old, self.state, iso, awake)
        (self.ref / "journal.jsonl").write_text("altered")
        with self.assertRaisesRegex(ValueError, "changed journal"):
            live.guest_marker(self.args, self.old, self.state, "debian", "awake")

    def test_carry_without_marker_still_needs_a_task_or_special_schedule(self):
        self.args.return_guest_marker = []
        with self.assertRaisesRegex(ValueError, "new environment"):
            self.simulate([])
