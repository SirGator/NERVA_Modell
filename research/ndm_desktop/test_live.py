"""Operator boundary tests with no QEMU or physical input."""

import io
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from . import live
from .vm import HEIGHT, WIDTH, Desktop, perimeter


class TestInterlock(unittest.TestCase):
    def test_interlock(self):
        image = Image.new("RGB", (WIDTH, HEIGHT), (66, 192, 173))
        self.assertTrue(perimeter(image))
        image.putpixel((WIDTH - 5, 32), (0, 0, 0))
        self.assertFalse(perimeter(image))
        self.assertFalse(perimeter(Image.new("RGB", (256, 200))))
        vm = Desktop(Path("."), None, None)
        with patch.object(vm, "snapshot", return_value=None):
            for act in ("left", "click", "a"):
                with self.assertRaises(RuntimeError):
                    vm.act(act, "manual")
        for act in ("enter", ["a", "b"], "left;right"):
            with self.assertRaises(ValueError):
                vm.act(act, "model")

    def test_bounds(self):
        vm = Desktop(Path("."), None, None)
        with patch.object(vm, "read"), patch.object(vm.device, "move") as send:
            for action in ("left", "down", "right", "up"):
                for _ in range(60):
                    old = vm.xy
                    vm.act(action, "model")
                    self.assertLessEqual(sum(abs(a - b) for a, b in zip(old, vm.xy)), 32)
                    self.assertTrue(80 <= vm.xy[0] < WIDTH - 80)
                    self.assertTrue(120 <= vm.xy[1] < HEIGHT - 120)
                    self.assertEqual(send.call_args.args[2], "model")
                    self.assertTrue(send.call_args.kwargs["absolute"])

    def test_takeover(self):
        # The second pause arrives while the first model response is in flight.
        # Only one *manual* keystroke is issued. No stale action on resume.
        commands = io.StringIO("run\npause\na\ntake\nb\npause\nrun\n")
        commands.isatty = lambda: True
        events, physical, steps = [], [], []

        class Fake:
            xy = (640, 400)

            def read(self, *args):
                return b"raw", {}

            def write(self, kind, **data):
                events.append((kind, data))

            def act(self, action, actor):
                physical.append((actor, action))

            def step(self, raw):
                steps.append(raw)
                return {"step": len(steps), "action": "click", "pixels": 0, "spikes": 0}

            def save(self, path):
                return "test"

        @contextmanager
        def model(*args):
            yield Fake()

        def readable(*args):
            return ([commands] if commands.tell() < len(commands.getvalue()) else [], [], [])

        cfg = SimpleNamespace(steps=2, seed=0, sensor=0, passive=0, restart=0, batch=False)
        with (
            TemporaryDirectory() as tmp,
            redirect_stdout(io.StringIO()),
            patch.object(live, "connected", model),
            patch("sys.stdin", commands),
            patch("select.select", readable),
            patch("time.sleep"),
        ):
            log = Fake()
            log.path = Path(tmp)
            self.assertEqual(live.session(cfg, log, Fake()), 2)
        self.assertEqual(steps, [b"raw", b"raw"])
        self.assertEqual(physical, [("manual", "b"), ("model", "click")])
        self.assertEqual([x["applied"] for k, x in events if k == "live"], [None, "click"])
        self.assertEqual([x["action"] for k, x in events if k == "manual"], ["b"])
        self.assertEqual(
            [x["state"] for k, x in events if k == "control"], ["run", "pause", "take", "pause", "run"]
        )


if __name__ == "__main__":
    unittest.main()
