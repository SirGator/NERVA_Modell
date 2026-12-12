import unittest

import numpy as np
from .context_raster import BAND, sort_band


class TileOrder(unittest.TestCase):
    def test_exact_rgb_and_boundaries(self):
        rng = np.random.default_rng(42)
        image = rng.integers(0,256,(800,1280,3),dtype=np.uint8)
        before = image.copy()
        changed = sort_band(image)
        self.assertTrue(np.array_equal(before,image))
        self.assertTrue(np.array_equal(changed[:BAND.start],image[:BAND.start]))
        self.assertTrue(np.array_equal(changed[BAND.stop:],image[BAND.stop:]))
        self.assertTrue(np.array_equal(changed,sort_band(changed)))
        self.assertFalse(np.array_equal(changed,image))
        for y in range(BAND.start,BAND.stop):
            r = ((y+1)*64-1)//800
            a,b = max(r*800//64,BAND.start),min((r+1)*800//64,BAND.stop)
            if y != a:
                continue
            for x in range(0,1280,20):
                old = [tuple(z) for z in image[a:b,x:x+20].reshape(-1,3)]
                new = [tuple(z) for z in changed[a:b,x:x+20].reshape(-1,3)]
                self.assertEqual(sorted(old),new)
