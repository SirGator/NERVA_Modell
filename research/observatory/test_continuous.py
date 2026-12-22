"""Check multi-block coordination without opening a guest."""

import fcntl
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import continuous, journal


class ContinuousTests(unittest.TestCase):
    def test_refuses_a_child_with_changed_experiment_settings(self):
        with tempfile.TemporaryDirectory() as work:
            parent = Path(work)
            journal.store(parent / "meta.json", {})
            previous = dict(native=dict(offset=512), display_awake="first image",
                            motor_homeostasis_input_rate=35.0, motor_homeostasis_current_limit=1.0)
            current = previous | dict(
                native=dict(offset=632), observations=120,
                parent=str(parent), parent_hash=journal.fingerprint(parent / "meta.json"),
            )
            with patch.object(continuous, "checkpoint", return_value=current):
                self.assertEqual(continuous.continuation(parent / "child", parent, previous, 120), current)
            for key, value in (("display_awake", "changed image"),
                               ("motor_homeostasis_current_limit", 0.5)):
                with self.subTest(key=key):
                    changed = current | {key: value}
                    with patch.object(continuous, "checkpoint", return_value=changed):
                        with self.assertRaisesRegex(ValueError, "expected continuation"):
                            continuous.continuation(parent / "child", parent, previous, 120)

    def test_blocks_follow_the_last_verified_checkpoint(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, output = root / "source", root / "session"
            source.mkdir()

            def save(folder, offset, **details):
                journal.store(folder / "meta.json", {"native": {"offset": offset},
                                                      "mode": "desktop-peak", **details})

            save(source, 512)
            parents = []

            def execute(command, *, stdout, stderr, check, pass_fds):
                child = Path(command[5])
                parent = Path(command[command.index("--resume") + 1])
                parents.append(parent)
                child.mkdir()
                save(child, 512 + 120 * len(parents), completed=True, observations=120, parent=str(parent),
                     parent_hash=journal.fingerprint(parent / "meta.json"))

            def status(folder):
                return json.loads((folder / "meta.json").read_text())

            with patch.object(continuous, "checkpoint", side_effect=status), \
                    patch.object(continuous.subprocess, "run", side_effect=execute):
                continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)
                self.assertEqual(parents, [source, output / "block-01"])
                with self.assertRaises(FileExistsError):
                    continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)
                continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4,
                                  resume=True)
                self.assertEqual(len(parents), 2)

    def test_refuses_to_continue_after_a_child_with_the_wrong_clock(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, output = root / "source", root / "session"
            source.mkdir()
            journal.store(source / "meta.json", {})
            parent = {"native": {"offset": 512}, "mode": "desktop-peak"}
            child = {"native": {"offset": 633}, "mode": "desktop-peak",
                     "observations": 120, "parent": str(source),
                     "parent_hash": journal.fingerprint(source / "meta.json")}
            with patch.object(continuous, "checkpoint", side_effect=[parent, child]), \
                    patch.object(continuous.subprocess, "run") as process:
                with self.assertRaisesRegex(ValueError, "expected continuation"):
                    continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)
                self.assertEqual(process.call_count, 1)

    def test_resume_reuses_verified_sections_and_archives_the_failed_attempt(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, output = root / "source", root / "session"
            source.mkdir()
            journal.store(source / "meta.json", {"native": {"offset": 512}, "mode": "desktop-peak"})
            started = []

            def execute(command, **_):
                child = Path(command[5])
                parent = Path(command[command.index("--resume") + 1])
                started.append(child)
                child.mkdir()
                if child.name == "block-02":
                    journal.store(child / "meta.json", {"completed": False})
                    raise subprocess.CalledProcessError(1, command)
                earlier = json.loads((parent / "meta.json").read_text())
                journal.store(child / "meta.json", dict(
                    native=dict(offset=earlier["native"]["offset"] + 120), mode="desktop-peak",
                    parent=str(parent), parent_hash=journal.fingerprint(parent / "meta.json"),
                    completed=True, observations=120,
                ))

            def checkpoint(folder):
                return json.loads((folder / "meta.json").read_text())

            settings = dict(blocks=2, windows=120, delay=0.4)
            with (patch.object(continuous, "checkpoint", side_effect=checkpoint),
                  patch.object(continuous.subprocess, "run", side_effect=execute)):
                with self.assertRaises(subprocess.CalledProcessError):
                    continuous.extend(root / "guest", source, output, **settings)
                with (output / "campaign.lock").open("a") as owner:
                    fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with self.assertRaises(BlockingIOError):
                        continuous.extend(root / "guest", source, output, resume=True, **settings)
                with self.assertRaisesRegex(ValueError, "campaign plan differs"):
                    continuous.extend(root / "guest", source, output, resume=True,
                                      **(settings | {"windows": 240}))
                continuous.extend(root / "guest", source, output, resume=True, **settings)
                self.assertEqual([path.name for path in started],
                                 ["block-01", "block-02", "block-02-retry-1"])
                self.assertFalse(checkpoint(output / "block-02")["completed"])
                self.assertEqual(checkpoint(output / "block-02-retry-1")["native"]["offset"], 752)
