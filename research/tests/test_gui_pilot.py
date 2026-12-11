import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


PILOT = Path(__file__).resolve().parents[1] / "gui-pilot"
sys.path.insert(0, str(PILOT))
try:
    spec = importlib.util.spec_from_file_location("pilot_run", PILOT / "run.py")
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
finally:
    sys.path.pop(0)


class FirstFrameTest(unittest.TestCase):
    def test_require_both_visible_marks_before_learning(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "screen.ppm"
            pixels = bytearray(70 * 50 * 3)

            def visible():
                path.write_bytes(b"P6\n70 50\n255\n" + pixels)
                return pilot.visible_board(path)

            def mark(x, y, color):
                offset = 3 * (y * 70 + x)
                pixels[offset:offset+3] = bytes(color)

            self.assertFalse(visible())
            mark(55, 21, (74, 223, 107))
            self.assertFalse(visible())
            mark(35, 26, (255, 211, 57))
            self.assertTrue(visible())
            mark(15, 26, (255, 211, 57))
            self.assertFalse(visible())
