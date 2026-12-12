import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

from .exposure import filter_frame


class FixedInput(unittest.TestCase):
    def test_exact_map_and_preservation(self):
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"source.ppm", Path(tmp)/"dim.ppm"
            pixels = bytes(range(256))*12000
            Image.frombytes("RGB", (1280, 800), pixels).save(src)
            filter_frame(src, dst)
            with Image.open(src) as original, Image.open(dst) as actual:
                self.assertEqual(original.tobytes(), pixels)
                self.assertEqual(actual.tobytes(), bytes(i//5 for i in range(256))*12000)
            with self.assertRaises(ValueError):
                filter_frame(src, src)
            Image.new("RGB", (800, 600)).save(src)
            with self.assertRaises(ValueError):
                filter_frame(src, dst)
