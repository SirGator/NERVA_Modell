"""Run with python3 -m unittest working_memory.test_memory in research."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from .capture import process
from .demo import demo, pictures
from .model import Register, compare, decay, learn, quantize, teaching, winner
from .score import trials
from .stimuli import ALPHABET, CUES, Display, plan, target


def potentials(i):
    row = np.zeros(30, dtype=np.int64)
    row[i] = 1 << 20
    return row


class Order(unittest.TestCase):
    def setUp(self):
        self.routes = [[0, 0, 1], [0, 1, 0], [1, 0, 0]]

    def run_reader(self, word, hint):
        reg = Register(self.routes)
        for c in word + " " * 16 + hint:
            self.assertIsNone(reg.step(potentials(ALPHABET.index(c)))["output"])
        results = [reg.step(potentials(29))["output"] for _ in range(10)]
        self.assertEqual(len(reg.slots), 0)
        return "".join(ALPHABET[k] for k in results if k is not None)

    def test_orders_repetitions_overflow(self):
        for word in ("V", "LL", "AABCDAAX", "ABCDEFXXK"):
            for hint in CUES:
                self.assertEqual(
                    self.run_reader(word, hint), target(dict(word=word[-8:], hint=hint))
                )

    def test_teaching_uses_visible_cue(self):
        tasks = [
            dict(start=0, cue=2, word="XY", hint="+"),
            dict(start=3, cue=5, word="XY", hint="="),
        ]
        scores = [potentials(ALPHABET.index(s)) for s in "XY%XY+"]
        self.assertEqual(teaching(scores, tasks), [[0, 1, 0], [0, 0, 0], [0, 0, 1]])

    def test_output_blocks_new_input(self):
        reg = Register(self.routes)
        steps = [reg.step(potentials(i)) for i in [3, 4, 27, 5, 6, 26, 29]]
        self.assertEqual([r["output"] for r in steps], [None, None, None, 4, 3, None, None])
        self.assertEqual(steps[-1]["stored"], 0)

    def test_tied_drive_silent(self):
        self.assertEqual(winner(np.array([1, 1, 0])), 29)
        reg = Register([[0, 0, 0]] * 3)
        for i in [0, 27, 29]:
            self.assertIsNone(reg.step(potentials(i))["output"])
        self.assertEqual(reg.slots, [])

    def test_signed_bounds(self):
        a = np.arange(-2048, 2049, dtype=np.int64)
        self.assertEqual(list(decay(np.array([-65, -1, 0, 1, 65]))), [-63, 0, 0, 0, 63])
        x, y = a, a + 129
        for _ in range(32):
            x, y = decay(x), decay(y)
            self.assertTrue((y > x).all())

    def test_score_early_and_missing(self):
        spec = dict(tasks=[dict(index=0, start=0, word="A", hint="%", cue=9, end=20)])
        rows = [dict(output=None, stored=1) for _ in range(20)]
        self.assertFalse(trials(spec, rows)[0]["correct"])
        rows[10]["output"] = 0
        self.assertTrue(trials(spec, rows)[0]["correct"])
        rows[9]["output"] = 0
        self.assertFalse(trials(spec, rows)[0]["correct"])
        with self.assertRaises(ValueError):
            trials(spec, rows[:-1])


class Adaptation(unittest.TestCase):
    def test_gap_boundary(self):
        from .replication import requests

        scores = np.array([[11, 4, 0], [4, 2, 12], [8, 8, 2], [-2, 5, -10]])
        self.assertEqual(requests(scores, 7), [0, 2, 3])

    def test_split_and_joint(self):
        rng = np.random.default_rng(42)
        x = rng.integers(0, 257, size=(70, 23))
        x[:, 0] = 256
        y = rng.integers(30, size=len(x))
        for alpha in (1.0, 100.0):
            initial = learn(x[:46], y[:46], alpha)
            snapshot = initial[0].copy()
            w, p = learn(x[46:], y[46:], alpha, initial)
            self.assertLess(compare(w, x, y, alpha), 1e-10)
            np.testing.assert_array_equal(initial[0], snapshot)
            joint = learn(x, y, alpha)
            np.testing.assert_array_equal(quantize(w)[0], quantize(joint[0])[0])
            np.testing.assert_array_equal(p, joint[1])

    def test_disjoint_tasks(self):
        previous = {t["word"] for t in plan("test")["tasks"]}
        later = {t["word"] for t in plan("new")["tasks"]}
        self.assertEqual(len(later), 60)
        self.assertTrue(later.isdisjoint(previous))
        for a, b in (("test", "font"), ("old", "new")):
            x, y = plan(a), plan(b)
            for key in ("tasks", "frames", "core", "n"):
                self.assertEqual(x[key], y[key])
            self.assertNotEqual(x["font"], y["font"])

    def test_reject_incomplete_camera_frame(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "shot"
            path.write_bytes(b"P6\n1280 800\n255\n")
            with self.assertRaises(ValueError):
                list(pictures([path]))


@unittest.skipUnless(
    os.getenv("RING_BINARY") and os.getenv("RING_POLICY"),
    "set RING_BINARY and RING_POLICY for the real circuit",
)
class Connected(unittest.TestCase):
    @unittest.skipUnless(
        os.getenv("FOCUS_BINARY") and os.getenv("FOCUS_POLICY"), "need two cameras"
    )
    def test_second_camera_only_on_request(self):
        from .stimuli import read, write
        from .focus import center

        spec = read(Path(os.environ["FOCUS_POLICY"]) / "division.json")
        for key in ("initial", "only", "joint"):
            spec[key]["weights"] = [[0] * 257 for _ in range(30)]
            spec[key]["weights"][0 if key == "joint" else 1][0] = 100
        image = Display("mono").render("L", 12, -10)
        self.assertNotEqual(center(image), image)
        self.assertEqual(center(center(image)), center(image))
        asked = []

        def camera(frame):
            asked.append(frame)
            return center(frame)

        for enabled in (True, False):
            with TemporaryDirectory() as work:
                root = Path(work)
                if not enabled:
                    spec["joint"] = spec["initial"]
                write(root / "division.json", spec)
                with process(
                    Path(os.environ["FOCUS_BINARY"]), 100000, 85, root, refocus=camera
                ) as step:
                    result = step(image)
                    self.assertEqual("probe" in result, enabled)
                    self.assertEqual(result["response"]["event"], 1)
                    self.assertEqual(result["response"]["stored"], 1)
        self.assertEqual(asked, [image])

    def test_binary_and_stream(self):
        binary = Path(os.environ["RING_BINARY"])
        policy = Path(os.environ["RING_POLICY"])
        result = list(demo(binary, policy, 100000, 985, "NERVA", "alle", 12, "mono", None))
        self.assertEqual([r["bis_hinweis"] for r in result], ["", "", ""])
        self.assertEqual([r["ausgabe"] for r in result], ["NERVA", "AVREN", ""])
        with TemporaryDirectory() as work:
            scene = Display("mono")
            paths = {}
            for i, c in enumerate("NERVA %"):
                paths[c] = Path(work) / str(i)
                paths[c].write_bytes(scene.render(c))
            sequence = [paths[c] for c in "NERVA" + " " * 12 + "%" + " " * 10]
            replay = list(demo(binary, policy, 100000, 985, None, None, None, None, sequence))
            self.assertEqual(replay[0]["impulse"], result[0]["impulse"])

    def test_bad_checkpoint(self):
        with TemporaryDirectory() as work:
            binary = Path(os.environ["RING_BINARY"])
            policy = Path(os.environ["RING_POLICY"])
            path = Path(work) / "state"
            with process(binary, 100000, 79, policy, save=path) as step:
                step(Display("mono").render("A"))
            sidecar = path.with_suffix(".working")
            blob = bytearray(sidecar.read_bytes())
            blob[-1] ^= 1
            sidecar.write_bytes(blob)
            with self.assertRaises((ValueError, RuntimeError)):
                with process(binary, 100000, 79, policy, load=path):
                    self.fail("damaged state accepted")


if __name__ == "__main__":
    unittest.main()
