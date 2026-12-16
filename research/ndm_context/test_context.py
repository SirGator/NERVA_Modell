"""Black-box checks on the actual native host and its durable boundary."""

import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_desktop.model import exchange
from neural_scaling import runner

from .analysis import RESULTS, validate
from .offset import ACTIONS
from .study import BIN


class Stream(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        path = self.root / "rgb"
        path.write_bytes(bytes(768))
        self.image = {"width": 16, "height": 16, "path": str(path)}
        self.args = ["--stream", "87001", "8701", "joint"]

    def stream(self, *args):
        process = subprocess.Popen(
            [BIN, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=self.root
        )

        def done():
            process.stdin.close()
            process.stdout.close()
            self.assertEqual(process.wait(timeout=10), 0)

        self.addCleanup(done)
        return process

    def reject(self, args, request=None):
        data = json.dumps(request).encode() + b"\n" if request else b""
        proc = subprocess.run(
            [BIN, *args],
            input=data,
            capture_output=True,
            check=False,
            timeout=10,
            cwd=self.root,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn(b"panic", proc.stderr)
        self.assertFalse(proc.stdout)

    def test_trace_equations_and_delay(self):
        # Constant RGB is physically silent. All h=1, also after several idle steps.
        for mode in ("joint", "fast", "leak", "fixed", "frozen"):
            proc = self.stream(*self.args[:-1], mode)
            f = [0.0] * 7
            l = [0.0] * 7
            seen = set()
            previous = "wait"
            for step in range(60):
                r = exchange(proc, self.image)
                self.assertEqual(r["pixels"], 0)
                c = ACTIONS.index(previous)
                for i in range(7):
                    if i == c and mode != "frozen":
                        seen.add(i)
                        expected = f[i] if mode == "fast" else (f[i] + l[i]) / 2
                        self.assertAlmostEqual(
                            r["response"]["missing"], 1 - expected, places=5
                        )
                        f[i] += 0.5 * (1 - f[i])
                        if mode != "fast":
                            l[i] += 0.125 * (1 - l[i])
                    else:
                        f[i] *= 0.75
                        if mode == "leak":
                            l[i] *= 0.9375
                self.assertEqual(r["fields"], [int(i in seen) for i in range(7)])
                self.assertEqual(r["step"], step + 1)
                previous = r["action"]
            if mode != "frozen":
                self.assertGreater(len(seen), 2)

    def test_resume_and_detach(self):
        proc = self.stream(*self.args)
        for _ in range(20):
            r = exchange(proc, self.image)
            if r["step"] >= 12 and r["action"] != "wait":
                break
        self.assertNotEqual(r["action"], "wait")
        checkpoint = self.root / "save"
        self.assertEqual(exchange(proc, {"save": str(checkpoint)}), {"saved": True})
        data = checkpoint.read_bytes()
        self.assertTrue(data.startswith(b"NDM2\x01"))
        restored = self.stream("--resume", checkpoint)
        detached = self.stream("--resume", checkpoint)
        self.assertTrue(exchange(detached, {"detach": True})["detached"])
        self.assertEqual(
            exchange(detached, self.image)["response"],
            {"current": 0, "missing": 0, "novel": 0},
        )
        for i in range(18):
            Path(self.image["path"]).write_bytes(bytes([255 * (i % 2)]) * 768)
            self.assertEqual(exchange(proc, self.image), exchange(restored, self.image))
        for bad in (
            data[:-1],
            b"NDM1" + data[4:],
            data + b"!",
            data[:25] + bytes([data[25] ^ 1]) + data[26:],
        ):
            checkpoint.write_bytes(bad)
            self.reject(["--resume", checkpoint])

    def test_no_external_context_or_task_command(self):
        for key in ("cue", "action", "effect", "label", "score", "branch"):
            self.reject(self.args, {**self.image, key: 1})
        self.reject(self.args, {**self.image, "height": 17})
        self.reject(self.args, {"detach": True, "reward": 0})

    def test_measurement_tampering(self):
        r = runner.load(RESULTS / "trials.json.gz")[0]
        r["result"]["steps"][40][3] = 0
        r["sha"] = runner.digest(r["result"])
        with self.assertRaisesRegex(ValueError, "feedback latency"):
            validate(r)


if __name__ == "__main__":
    unittest.main()
