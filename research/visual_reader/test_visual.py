"""Protocol tests. Set VISUAL_BINARY to exercise the actual Rust process."""

import itertools
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image, ImageOps
import torch

from .answer import Answerer, boxes
from .ask import proof
from .certify import stable
from .image import HEIGHT, decode, sufficient, strip, write
from .locate import Finder
from .native import bridge, WIDTH, GAIN
from .scan import foreground, grayscale, segments
from .temporal import Temporal, collapse, events


class Vision(unittest.TestCase):
    @torch.inference_mode()
    def test_channel_interventions(self):
        torch.manual_seed(19)
        x = torch.randint(-8, 9, (1, 36, 2 * HEIGHT), dtype=torch.int8)
        original = x.clone()
        lengths = torch.tensor([12])
        full = Temporal().eval()
        for signals, hidden in [("level", slice(HEIGHT, None)), ("change", slice(None, HEIGHT))]:
            net = Temporal(signals).eval()
            net.load_state_dict(full.state_dict())
            masked = x.clone()
            masked[:, :, hidden] = 0
            features = net.states(x, lengths)
            self.assertTrue(torch.equal(features, full.states(masked, lengths)))
            self.assertFalse(torch.equal(features, full.states(x, lengths)))
            self.assertTrue(torch.equal(x, original))
        with self.assertRaises(ValueError):
            Temporal("invalid")

    def test_change_and_level(self):
        pixels = np.array([0, 15, 16, 47, 48, 239, 240, 255, 0], np.uint8)
        out = events(pixels[None, :, None])[0]
        np.testing.assert_array_equal(out[:, 0], [0, 0, 1, 1, 2, 7, 8, 8, 0])
        np.testing.assert_array_equal(out[:, 1], [0, 0, 1, 0, 1, 5, 1, 0, -8])
        np.testing.assert_array_equal(out[:, 0], np.cumsum(out[:, 1]))

    def test_minimal_ctc_paths(self):
        costs = {}
        for length in range(6):
            for ticks in itertools.product(range(3), repeat=length):
                costs.setdefault(collapse(ticks), length)
        for length in range(4):
            for target in itertools.product([1, 2], repeat=length):
                self.assertEqual(costs[decode(target)], sufficient(target))
        self.assertEqual(collapse([0, 2, 2, 0, 2, 2]), "aa")

    def test_margin_with_signed_products_and_tie(self):
        q = np.array([[-10.0], [0.0], [8.0]])
        w = np.array([[-4.0], [4.0]])
        scores = q @ w.T
        ok = stable(scores, q, w)
        np.testing.assert_array_equal(ok, [True, False, True])
        for a, b, c, d, e in itertools.product([-0.5, 0.5], repeat=5):
            perturbed = (q + a) @ (w + [[b], [c]]).T + [d, e]
            np.testing.assert_array_equal(perturbed.argmax(1)[ok], scores.argmax(1)[ok])

    def test_segments_and_polarity(self):
        blank = Image.new("L", (90, 52), 255)
        self.assertEqual(segments(foreground(blank)), [])
        with self.assertRaises(ValueError):
            strip(foreground(blank))
        # A detached dot belongs to the first line.
        blank.paste(0, (6, 3, 8, 5))
        blank.paste(0, (6, 7, 40, 17))
        blank.paste(0, (2, 27, 45, 43))
        for page in [blank, ImageOps.invert(blank)]:
            ink = foreground(page)
            self.assertEqual(segments(ink), [(6, 3, 40, 17), (2, 27, 45, 43)])
            self.assertEqual(strip(ink).shape[1], HEIGHT)

    def test_alpha(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "alpha.png"
            im = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
            im.putpixel((1, 1), (0, 0, 0, 255))
            im.save(path)
            gray = grayscale(path)
            self.assertEqual(gray.getpixel((1, 1)), 0)
            self.assertEqual(gray.getpixel((5, 5)), 255)

    def test_original_coordinates_and_escaping(self):
        marks = [[2, 5, 22, 12], [2, 21, 30, 30]]
        page = dict(
            text="Anna liest",
            lines=[dict(start=0, end=4, box=marks[0]), dict(start=5, end=10, box=marks[1])],
        )
        self.assertEqual(boxes(page, dict(answer="Anna", start=0, end=4)), marks[:1])
        self.assertEqual(boxes(page, dict(answer=page["text"], start=0, end=10)), marks)
        self.assertEqual(boxes(page["text"], dict(answer="Anna", start=0, end=4)), [])
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mark.html"
            result = dict(zeilen=marks, quelle="<x>", frage="<script>", antwort="A & B", seite=1)
            im = Image.new("L", (40, 40))
            proof(path, result, im, page)
            value = path.read_text()
            self.assertIn("&lt;script&gt;", value)
            self.assertNotIn("<x>", value)
            self.assertIn("A &amp; B", value)
            self.assertEqual(value.count("<rect "), 2)
            with self.assertRaises(FileExistsError):
                proof(path, result, im, page)

    def test_repeated_and_empty_sources(self):
        engine = object.__new__(Answerer)
        engine.encoder = SimpleNamespace(
            tokenizer=SimpleNamespace(encode=lambda s, **_: SimpleNamespace(ids=s.split()))
        )
        for text in ["  ", "Frage " * 61]:
            with self.assertRaises(ValueError):
                engine.respond([("a", text)])
        self.assertTrue(engine.respond([("", "Wer?")])[0]["empty"])
        with self.assertRaises(ValueError):
            Finder(None, {"a": " "}, engine)
        one = Finder(None, {"b": "Gleich", "a": {"text": "Gleich"}, "c": ""}, engine)
        self.assertEqual(one.locate(["Wo?"])[0]["pages"], ["a", "b"])

    @unittest.skipUnless(os.environ.get("VISUAL_BINARY"), "set VISUAL_BINARY")
    def test_native(self):
        with TemporaryDirectory() as tmp:
            rule = Path(tmp) / "rule.json"
            weights = np.zeros((3, WIDTH), dtype=int)
            weights[1, 0] = 1
            weights[2, 0] = -1
            write(rule, dict(weights=weights.tolist(), bias=[0, 0, 0]))
            with bridge(Path(os.environ["VISUAL_BINARY"]), rule) as cells:
                rng = np.random.default_rng(44)
                for pixels in [
                    np.tile(np.arange(256, dtype=np.uint8)[:, None], (1, HEIGHT)),
                    rng.integers(0, 256, (503, HEIGHT), dtype=np.uint8),
                ]:
                    result, _ = cells.sense(pixels)
                    np.testing.assert_array_equal(result, events(pixels[None])[0])
                x = np.zeros((6, WIDTH), dtype=np.float32)
                x[:, 0] = np.array([3, 3, 0, 4, -2, -2]) / GAIN
                top, gap, pulses, clipped = cells.emit(x)
                np.testing.assert_array_equal(top, [1, 1, 0, 1, 2, 2])
                np.testing.assert_array_equal(gap, [3, 3, 0, 4, 2, 2])
                np.testing.assert_array_equal(pulses, [1, 0, 0, 1, 2, 0])
                self.assertEqual(clipped, 0)
                x[0, 0] = np.nan
                with self.assertRaises(ValueError):
                    cells.emit(x)


if __name__ == "__main__":
    unittest.main()
