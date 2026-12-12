"""H152–153. Position-free counts of dark 3×3 patterns in a single frame."""
import numpy as np


def counts(gray):
    """Count every pixel centre, including all-light and all-dark fields.

    The input is the sum of three attenuated RGB channels. Outside the
    screen all bits are light. Bit 0 is top left, bit 8 bottom right.
    """
    gray = np.asarray(gray)
    if gray.ndim != 2 or gray.dtype.kind not in "iu" or (
            gray.size and (gray.min() < 0 or gray.max() > 153)):
        raise ValueError("expected a 2-D integer raster with values in 0..153")
    h, w = gray.shape
    dark = np.zeros((h+2, w+2), dtype=np.uint16)
    dark[1:-1, 1:-1] = gray <= 71
    # Form each horizontal triplet once and reuse it in adjacent rows.
    rows = dark[:, :-2] | (dark[:, 1:-1] << 1) | (dark[:, 2:] << 2)
    codes = rows[:-2] | (rows[1:-1] << 3) | (rows[2:] << 6)
    return np.bincount(codes.ravel(), minlength=512).astype(np.int64, copy=False)
