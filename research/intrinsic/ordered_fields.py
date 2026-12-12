"""H155. Ordered pairs of local dark patterns on the complete sensor frame."""
from math import isqrt

import numpy as np


DISTANCES = (4, 8, 16, 24, 32, 48, 64, 96)


def counts(gray):
    """Count rightward pairs first, then downward pairs at the same distances.

    Every pixel anchors the top left of one 2×2 field. Bright padding
    completes edge fields but never supplies another anchor.
    """
    gray = np.asarray(gray)
    if gray.ndim != 2 or gray.dtype.kind not in "iu" or (
            gray.size and (gray.min() < 0 or gray.max() > 153)):
        raise ValueError("expected a 2-D integer raster with values in 0..153")
    h, w = gray.shape
    dark = np.zeros((h+1, w+1), dtype=np.uint8)
    dark[:h, :w] = gray <= 71
    rows = dark[:, :-1] | (dark[:, 1:] << 1)
    codes = rows[:-1] | (rows[1:] << 2)
    first = codes << 4
    hist = np.empty((2, len(DISTANCES), 256), dtype=np.int64)
    for i, d in enumerate(DISTANCES):
        right = first[:, :-d] | codes[:, d:]
        down = first[:-d, :] | codes[d:, :]
        hist[0, i] = np.bincount(right.ravel(), minlength=256)
        hist[1, i] = np.bincount(down.ravel(), minlength=256)
    return hist.ravel()


def encode(hist):
    """Map each count n to min(255, isqrt(16*n))."""
    hist = np.asarray(hist)
    if hist.shape != (4096,) or hist.dtype.kind not in "iu" or hist.min() < 0:
        raise ValueError("expected 4096 nonnegative integer counts")
    return np.fromiter((min(255, isqrt(16*int(n))) for n in hist), dtype=np.int64, count=4096)
