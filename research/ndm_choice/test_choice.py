"""Protocol, local residuals, deterministic forks and analysis denominators."""

import json
import subprocess
import unittest
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_desktop.model import exchange

from .analysis import effect_at, recovery
from .study import BIN


@contextmanager
def process(*args):
    with subprocess.Popen(
        [BIN, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        try:
            yield p
        finally:
            p.stdin.close()
            if p.wait(timeout=10):
                raise AssertionError("invalid native exit")


class Choice(unittest.TestCase):
    def test_clock_and_boundaries(self):
        for family in (8611, 8612, 8613):
            a = family % 7
            b = (family + 2) % 7
            self.assertEqual(
                [effect_at(n, a, family) for n in (200, 201, 400, 401)], [a, -1, -1, a]
            )
            self.assertEqual(
                [effect_at(n, b, family) for n in (200, 201, 400, 401)], [b, b, b, -1]
            )
        cmd = [-1] * 600
        cmd[200:204] = [1, -1, 1, 2]
        cmd[399:401] = [3, 4]
        images = [-1] * 600
        images[203] = 2
        images[400] = 4
        self.assertEqual(recovery(cmd, images), ([3, 1], 1))

    def test_checkpoint_detach_and_no_labels(self):
        with TemporaryDirectory() as d:
            base = Path(d)
            raw = base / "sample.rgb"
            msg = {"path": str(raw), "width": 16, "height": 16}
            save = base / "state.ndm"
            raw.write_bytes(bytes(768))
            white = bytes([255]) * 48 + bytes(720)
            with process("--stream", "86000", "8600", "joint") as p:
                for i in range(24):
                    raw.write_bytes(white if i % 2 else bytes(768))
                    tick = exchange(p, msg)
                self.assertNotEqual(tick["action"], "wait")
                self.assertEqual(exchange(p, {"save": str(save)}), {"saved": True})
                uninterrupted = exchange(p, msg)
                self.assertGreater(uninterrupted["response"]["missing"], 0.0)
                self.assertEqual(uninterrupted["pixels"], 0)
            with process("--resume", save) as p:
                self.assertEqual(exchange(p, msg), uninterrupted)
            with process("--resume", save) as p:
                self.assertEqual(exchange(p, {"detach": True}), {"detached": True})
                independent = exchange(p, msg)
                self.assertEqual(independent["step"], 25)
                self.assertEqual(
                    independent["response"],
                    {"novel": 0.0, "missing": 0.0, "current": 0.0},
                )
            with process("--stream", "86000", "8600", "frozen") as p:
                for i in range(18):
                    raw.write_bytes(white if i % 2 else bytes(768))
                    tick = exchange(p, msg)
                    self.assertEqual(tick["response"]["missing"], 0.0)
                    self.assertEqual(tick["changes"] + tick["growth"], 0)
            bad = base / "truncated.ndm"
            bad.write_bytes(save.read_bytes()[:-1])
            for args, data in [
                (["--resume", bad], {}),
                (["--stream", "1", "2"], dict(**msg, blocked=True)),
            ]:
                out = subprocess.run(
                    [BIN, *args],
                    input=json.dumps(data).encode(),
                    capture_output=True,
                    timeout=10,
                    check=False,
                )
                self.assertNotEqual(out.returncode, 0)
                self.assertFalse(out.stdout)


if __name__ == "__main__":
    unittest.main()
