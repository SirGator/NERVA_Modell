"""Only the sealed 62,853 → 74,853 continuation may come from another archive."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_followup as followup
from . import intrinsic_information as probe
from . import intrinsic_line as replay
from . import journal, open_line


class LastSegmentTests(TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name) / "original"
        self.pilot = Path(work.name) / "pilot"
        self.parent = self.root / "guarded/segment-0006"
        self.last = Path(work.name) / "paired/guarded/segment-0001"
        self.seal = self.last.with_name("segment-0001-summary.json")
        self.parent.mkdir(parents=True)
        self.last.mkdir(parents=True)
        self.previous = {
            "config": {"plastic": True, "verify": True},
            "native": {"offset": 62853},
            "mode": "desktop-peak",
            "return_marker": "same",
            "display_awake": "same",
        }
        journal.store(self.parent / "meta.json", self.previous)
        self.child = self.previous | {
            "native": {"offset": 74853},
            "parent": str(self.parent),
            "parent_hash": journal.fingerprint(self.parent / "meta.json"),
            "apps": list(open_line.APPS),
            "steps": 2000,
            "observations": 12000,
            "rest_phases": [2],
            "snapshot": "final",
            "guest_returns": [],
        }

    def publish(self, offset=74853):
        seal = {"offset": offset, "snapshot": "final", "phases": [{"windows": 2000}] * 6}
        journal.store(self.seal, seal)

    def load(self):
        # Keep the real continuation checks. Skip only the large journal and model.
        with (
            patch.object(journal, "validated", return_value=self.child),
            patch.object(journal, "native_input"),
        ):
            return replay.sealed_input(
                self.root, 7, self.parent, self.previous, self.last, wait=True
            )

    def test_wait_then_validate_and_never_accept_a_different_parent(self):
        with patch.object(replay.time, "sleep", side_effect=lambda _: self.publish()) as wait:
            self.assertEqual(self.load(), (self.last, self.child))
            wait.assert_called_once()
        for key, wrong in (
            ("parent", str(self.last)),
            ("parent_hash", "wrong"),
            ("config", self.child["config"] | {"seed": 12}),
            ("native", {"offset": 74854}),
            ("new_environment", True),
        ):
            with (
                self.subTest(key=key),
                patch.dict(self.child, {key: wrong}),
                self.assertRaises(ValueError),
            ):
                self.load()
        with (
            patch.dict(self.child, {"carried_model": "different", "new_environment": False}),
            self.assertRaises(ValueError),
        ):
            self.load()
        self.publish(62853)
        with self.assertRaisesRegex(ValueError, "seal"):
            self.load()

    def test_no_wait_on_earlier_segments_and_one_hour_limit_on_final(self):
        with patch.object(replay.time, "sleep") as sleep:
            with self.assertRaisesRegex(ValueError, "unsealed"):
                replay.sealed_input(self.root, 6, self.parent, {}, self.last, wait=True)
            sleep.assert_not_called()
            with (
                patch.object(replay.time, "monotonic", side_effect=[100, 3699, 3700]),
                self.assertRaises(TimeoutError),
            ):
                self.load()
            sleep.assert_called_once_with(1)
        for offset in (1000, 14853, 38853, 62853):
            with self.assertRaises(ValueError):
                replay.final_path(self.last, offset, self.pilot)

    def test_followup_routes_only_the_last_replay_and_probe_to_the_copy(self):
        first = self.pilot / "14853"
        first.mkdir(parents=True)
        binary = self.pilot / "binary"
        binary.write_bytes(b"fixture")
        journal.store(
            first / "summary.json",
            {
                "seed": None,
                "binary": journal.fingerprint(binary),
                "hashes": {"intact": "h"},
                "expected": "h",
            },
        )
        with patch.object(replay, "run") as resume, patch.object(probe, "run") as observe:
            followup.follow(self.root, self.pilot, binary, self.last)
        for fn in (resume, observe):
            paths = [x.kwargs["last_segment"] for x in fn.call_args_list]
            self.assertEqual(paths, [None, self.last])

    def test_information_reads_feedback_from_the_same_continuation(self):
        self.publish()
        for n in (62853, 74853):
            (self.pilot / str(n)).mkdir(parents=True)
        journal.store(self.pilot / "62853/summary.json", {})
        journal.store(
            self.pilot / "74853/summary.json",
            {
                "parent_summary": journal.fingerprint(self.pilot / "62853/summary.json"),
            },
        )
        history = {self.parent: self.previous, self.last: self.child}
        with (
            patch.object(probe.rate, "prepare", return_value=({}, [{}, self.previous], [], [])),
            patch.object(journal, "validated", side_effect=history.__getitem__),
            patch.object(journal, "native_input"),
            patch.object(probe, "verify_models"),
            patch.object(probe, "pending", side_effect=StopIteration) as feedback,
            self.assertRaises(StopIteration),
        ):
            probe.run(self.root, self.pilot, 74853, last_segment=self.last)
        feedback.assert_called_once_with(self.last, self.child, 74853)
