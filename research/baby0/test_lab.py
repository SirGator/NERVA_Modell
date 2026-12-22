"""Deterministic tests of the external laboratory. No display or running QEMU needed."""

import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from .compare_transfer import compare
from .control import Operator, valid
from .guest import Toys
from .run import record_use
from .state import Journal, detach, locked
from .transfer import ARMS
from .vm import DIRECTIONS, FUNCTIONS, Surface, guest_directory, motion


class Lab(unittest.TestCase):
    def test_compare_transfer_rejects_unpaired_or_inconsistent_probes(self):
        with TemporaryDirectory() as tmp:
            group = Path(tmp) / "probe"
            for arm in ARMS:
                directory = Path(f"{group}-{arm}")
                directory.mkdir()
                hit = arm == "joint"
                record = dict(
                    arm=arm, seed=1, sensor=2, direction="left", moves=8, target="page",
                    guest_step=12, guest_digest="guest", start_frame="before", start_xy=[1, 2],
                    model_step=0 if arm == "initial" else 12, hits=int(hit),
                    first_hit=1 if hit else None,
                    steps=[dict(step=1, rgb="before", after="after", action="click",
                                event=dict(click="page", used=hit), changes=0, growth=0)],
                )
                (directory / "probe.json").write_text(json.dumps(record))

            self.assertEqual(compare([group], 1)["successes"],
                             dict(joint=1, initial=0, frozen=0, random=0))
            with self.assertRaisesRegex(ValueError, "duplicate probe condition"):
                compare([group, group], 1)
            path = Path(f"{group}-random") / "probe.json"
            record = json.loads(path.read_text())
            record["start_xy"] = [2, 1]
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "unmatched probe conditions"):
                compare([group], 1)
            record["hits"] = 1
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "incorrect target count"):
                compare([group], 1)

    def test_guest_semantics(self):
        with TemporaryDirectory() as tmp:
            note = Path(tmp) / "Notiz.txt"
            app = Toys(note)
            state = {"seen": 0, "uses": {}}

            def tap(i):
                e = app.click(180 + (i % 4) * 300, 180 + (i // 4) * 200)
                self.assertEqual(e["click"], FUNCTIONS[i])
                return e

            for i in (7, 8, 9, 10):
                self.assertFalse(tap(i)["used"])
            for i in (0, 1, 2, 3, 4, 5, 6, 11):
                self.assertEqual(record_use(state, {"event": tap(i)}), FUNCTIONS[i])
                self.assertIsNone(record_use(state, {"event": tap(i)}))
            for ch in "ab":
                self.assertEqual(app.press(ch), {"key": ch})
            for i in (8, 7, 9):
                self.assertEqual(record_use(state, {"event": tap(i)}), FUNCTIONS[i])
            self.assertEqual(app.text, "ab")
            self.assertEqual(note.read_text(), "ab")
            post = tap(10)
            self.assertEqual(post["post"], "ab")
            self.assertEqual(app.text, "")
            self.assertEqual(record_use(state, {"event": post}), "post")
            self.assertEqual(state["seen"], (1 << len(FUNCTIONS)) - 1)
            self.assertEqual(app.letter("Hello"), {"received": 5})
            with self.assertRaises(ValueError):
                app.letter("x\n")
            with self.assertRaises(ValueError):
                app.press("enter")

    def test_relative_motion(self):
        point = (640, 400)
        for key in DIRECTIONS:
            for _ in range(60):
                after, clipped, blocked = motion(point, key)
                self.assertLessEqual(sum(abs(a - b) for a, b in zip(after, point)), 32)
                self.assertTrue(80 <= after[0] <= 1199 and 120 <= after[1] <= 679)
                self.assertEqual(blocked, after == point)
                point = after
            self.assertTrue(clipped and blocked)

    def test_guest_directory_uses_the_selected_volume_and_cleans_up(self):
        with TemporaryDirectory() as work, patch("tempfile.tempdir", work):
            with guest_directory() as alias:
                self.assertEqual(alias.parent, Path("/tmp"))
                self.assertEqual(alias.resolve().parent, Path(work))
                (alias / "screen.ppm").write_bytes(b"frame")
                self.assertEqual((Path(work) / alias.name / "screen.ppm").read_bytes(), b"frame")
            self.assertFalse(alias.is_symlink())
            self.assertFalse((Path(work) / alias.name).exists())

    def test_frame_settling_checks_consecutive_reads(self):
        surface = SimpleNamespace(read=lambda: next(frames), verify_rendered_cursor=False)
        with patch("baby0.vm.time.sleep"):
            frames = iter([b"a", b"b", b"b"])
            self.assertEqual(Surface.settled_frame(surface), (b"b", 3))
            frames = iter(bytes([value]) for value in range(9))
            with self.assertRaisesRegex(RuntimeError, "no stable response frame"):
                Surface.settled_frame(surface)

    def test_operator(self):
        with TemporaryDirectory() as tmp:
            op = Operator(Path(tmp), True)
            self.assertFalse(op.accept("a"))
            self.assertFalse(op.accept("text hi"))
            op.mode = "pause"
            self.assertFalse(op.accept("click"))
            self.assertTrue(op.accept("text hi"))
            op.mode = "take"
            self.assertTrue(op.accept("left"))
            for bad in ("enter", "text \n", "left right", "text " + "x" * 49):
                self.assertFalse(valid(bad))
            op.close()
        with patch("baby0.state.exchange", return_value={"detached": True}) as request:
            detach(SimpleNamespace(proc=8))
            request.assert_called_once_with(8, {"detach": True})

    def test_committed_prefix(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            with locked(root, False):
                with self.assertRaises(BlockingIOError), locked(root, True):
                    self.fail("duplicate owner")
                data = b"abc"
                saved = {"offset": 3, "journal": hashlib.sha256(data).hexdigest()}
                path = root / "test"
                path.write_bytes(data + b"def")
                with path.open("r+b") as f:
                    Journal(root, f, saved)
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual((root / "interrupted.jsonl").read_bytes(), b"def")
                path.write_bytes(b"bad")
                with self.assertRaises(ValueError), path.open("r+b") as f:
                    Journal(root, f, saved)


    def test_journal_limit_applies_to_append_and_resume(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "journal.jsonl"
            with path.open("w+b") as stream:
                log = Journal(root, stream, {}, max_bytes=96)
                log.append("start", step=0)
                offset = stream.tell()
                saved = {"offset": offset, "journal": log.hash.hexdigest()}
                with self.assertRaisesRegex(ValueError, "journal limit"):
                    log.append("live", step=1, payload="a" * 100)
                self.assertEqual(stream.tell(), offset)

            with path.open("r+b") as stream:
                with self.assertRaisesRegex(ValueError, "journal bounds"):
                    Journal(root, stream, saved, max_bytes=offset - 1)
                log = Journal(root, stream, saved, max_bytes=96)
                log.append("end", step=0)
                self.assertGreater(stream.tell(), offset)


if __name__ == "__main__":
    unittest.main()
