"""Independent fixtures for the passive P6 sensor analysis."""
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from .sensory_audit import audit, features, read_ppm


class SensoryAuditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def write(self, name, frame):
        path = self.directory / name
        h, w, _ = frame.shape
        path.write_bytes(f"P6\n# test\n{w} {h}\r\n255\r\n".encode() + frame.tobytes())
        return path

    def test_strict_ppm_and_exact_raster_start(self):
        image = np.array([[[10, 32, 35], [13, 9, 0]]], dtype=np.uint8)
        path = self.write("sample.ppm", image)
        np.testing.assert_array_equal(read_ppm(path), image)
        data = path.read_bytes()
        for invalid in [data[:-1], data+b" ", data.replace(b"255", b"254"),
                        data.replace(b"P6", b"P3"), data.replace(b"2 1", b"2 2")]:
            path.write_bytes(invalid)
            with self.assertRaises(ValueError):
                read_ppm(path)

    def test_uneven_grid_against_scalar_float32_raster_scan(self):
        rgb = np.random.default_rng(42).integers(256, size=(43, 79, 3), dtype=np.uint8)
        n = 8
        f = np.float32
        reference = [[], [], [], []]
        for y in range(n):
            for x in range(n):
                block = rgb[y*43//n:(y+1)*43//n, x*79//n:(x+1)*79//n].reshape(-1, 3)
                total = f(0)
                for r, g, b in block:
                    total += (f(.2126)*r + f(.7152)*g + f(.0722)*b) / f(255)
                reference[0].append(total / f(len(block)))
                for c in range(3):
                    reference[c+1].append(f(sum(map(int, block[:, c]))) / f(255*len(block)))
        result = features(rgb, n)
        np.testing.assert_array_equal(result["gray"], reference[0])
        np.testing.assert_array_equal(result["rgb"], np.ravel(reference[1:]))

    def test_nuisance_is_separated_without_rebinning(self):
        black = np.zeros((16, 16, 3), dtype=np.uint8)
        a = black.copy()
        b = black.copy()
        a[0, 0] = b[0, 1] = 255
        b[15, 15, 0] = 255
        paths = [self.write("a", a), self.write("b", b)]
        result = audit(paths, repeat=paths, roi=(0, 0, 2, 1), resolutions=(8, 16))
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["pixels"], [dict(i=0, j=1, changed=3, outside_roi=1)])
        self.assertEqual(result["elapsed_us"], 49999)
        for run in result["runs"]:
            self.assertEqual(run["full"]["positive_margins"], 4)
            masked = run["roi_only"]
            if run["resolution"] == 8:
                self.assertEqual(masked["positive_margins"], 0)
                self.assertEqual(masked["ceiling"], .5)
                self.assertEqual(masked["pairs"][0]["poisson_upper"], .5)
            else:
                self.assertEqual(masked["ceiling"], 1.)
                self.assertEqual(masked["positive_margins"], 4)

    def test_crossed_repeats_are_not_a_success(self):
        a = self.write("a", np.zeros((8, 8, 3), dtype=np.uint8))
        b = self.write("b", np.full((8, 8, 3), 255, dtype=np.uint8))
        run = audit([a, b], [b, a], resolutions=(8,))["runs"][0]
        self.assertEqual(run["full"]["positive_margins"], 0)
        self.assertTrue(all(x < 0 for x in run["full"]["margins_hz"]))

    def test_time_quantization_and_poisson_bound(self):
        image = np.zeros((8, 8, 3), dtype=np.uint8)
        a = self.write("a", image)
        image[0, 0, 0] = 255
        b = self.write("b", image)
        image[0, 0, 0] = 254
        c = self.write("c", image)
        run = audit([a, b, c], resolutions=(8,))["runs"][1]
        ab, _, bc = run["full"]["pairs"]
        self.assertEqual(ab["changed_channels"], 1)
        self.assertEqual(ab["deterministic_count_channels"], 1)
        self.assertEqual(bc["deterministic_count_channels"], 0)
        self.assertEqual(bc["deterministic_train_channels"], 1)
        mu = 120 * 0.049999
        self.assertAlmostEqual(ab["on_off_expected_spikes"], mu)
        self.assertAlmostEqual(ab["poisson_upper"], (1 + math.sqrt(1-math.exp(-mu))) / 2)
        # A first crossing at exactly 50 ms lies just outside this window.
        pair = audit([a, b], resolutions=(8,), max_rate_hz=20)["runs"][1]["full"]["pairs"][0]
        self.assertEqual(pair["deterministic_train_channels"], 0)

    def test_reject_invalid_protocol(self):
        path = self.write("a", np.zeros((8, 8, 3), dtype=np.uint8))
        for opts in [dict(repeat=[path]), dict(roi=(-1, 0, 1, 1)), dict(roi=(0, 0, 9, 1)),
                     dict(max_rate_hz=float("nan")), dict(duration_ms=0.0001),
                     dict(resolutions=(16,)), dict(resolutions=())]:
            with self.assertRaises(ValueError):
                audit([path, path], **dict({"resolutions": (8,)}, **opts))


if __name__ == "__main__":
    unittest.main()
