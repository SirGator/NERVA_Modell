"""Passive full-screen sensor audit. Requires NumPy and lossless P6 frames.

Run from research/ with frames in experimental order, e.g.
python3 -m observatory.sensory_audit a.ppm b.ppm --repeat a2.ppm b2.ppm

The optional ROI is an *offline counterfactual*. The background of the first
frame replaces all pixels outside it, without cropping or shifting any bin.
The live model never receives these images, coordinates, labels or scores.
Positive margins test separation of two matched batches, not learned behavior.
Full-frame distinctions can be caused by clock changes, focus, cursor or caret.
"""
import argparse
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import re

import numpy as np


MODEL_SIZES = (8, 16, 64)  # SensorConfig::validate at the time of this audit
RESOLUTIONS = (8, 16, 32, 64, 128, 256)
MAX_PIXELS = 16_777_216


def read_ppm(path):
    """Match nerva-qemu Frame::from_ppm, including whitespace-valued pixels."""
    data = Path(path).read_bytes()
    if len(data) > 3 * MAX_PIXELS + 4096:
        raise ValueError("screendump exceeds image size limit")
    cursor = 0
    fields = []
    while len(fields) < 4:
        token = re.compile(rb"(?:[ \t\f\r\n]|#[^\n]*\n)*([^ \t\f\r\n#]+)").match(data, cursor)
        if not token:
            raise ValueError("missing PPM field")
        cursor = token.end()
        fields.append(token[1])
    if (fields[0] != b"P6" or fields[3] != b"255" or
            not all(re.fullmatch(rb"\+?[0-9]+", x) for x in fields[1:3])):
        raise ValueError("expected an 8-bit binary P6 frame")
    w, h = map(int, fields[1:3])
    if data[cursor:cursor+1] not in (b"\r", b"\n", b"\t", b" ", b"\f"):
        raise ValueError("missing PPM raster delimiter")
    cursor += 2 if data[cursor:cursor+2] == b"\r\n" else 1
    if not 0 < w*h <= MAX_PIXELS or len(data) - cursor != 3*w*h:
        raise ValueError("invalid PPM raster size")
    return np.frombuffer(data, np.uint8, offset=cursor).reshape(h, w, 3)


def _luminance(rgb):
    r, g, b = rgb.astype(np.float32).transpose(2, 0, 1)
    return (0.2126*r + 0.7152*g + 0.0722*b) / 255.0


def features(rgb, n, gray=None):
    """Reproduce grayscale() and rgb_planes() with the same f32 rounding."""
    h, w, _ = rgb.shape
    if n < 1 or n > min(h, w):
        raise ValueError("sensor grid must fit the frame")
    x, y = np.arange(n+1)*w//n, np.arange(n+1)*h//n
    dx, dy = np.diff(x), np.diff(y)
    area = np.outer(dy, dx).astype(np.float32)
    sums = np.add.reduceat(rgb, y[:-1], axis=0, dtype=np.uint64)
    sums = np.add.reduceat(sums, x[:-1], axis=1)
    planes = sums.astype(np.float32).transpose(2, 0, 1) / (255.0*area)

    # np.sum can reorder additions. Accumulate in raster order within each
    # rectangle, grouping bins by shape on non-divisible screens.
    if gray is None:
        gray = _luminance(rgb)
    out = np.empty((n, n), dtype=np.float32)
    for height in np.unique(dy):
        iy = np.flatnonzero(dy == height)
        rows = y[iy, None] + np.arange(height)
        for width in np.unique(dx):
            ix = np.flatnonzero(dx == width)
            cols = x[ix, None] + np.arange(width)
            block = gray[rows[:, None, :, None], cols[None, :, None, :]]
            seq = block.reshape(len(iy), len(ix), -1)
            out[np.ix_(iy, ix)] = np.cumsum(seq, axis=-1, dtype=np.float32)[..., -1]
    return {"gray": np.clip(out/area, 0, 1).ravel(), "rgb": planes.ravel()}


def _pixel_stats(a, b, rect):
    changed = np.any(a != b, axis=2)
    total = int(changed.sum())
    stats = {"changed": total}
    if rect is not None:
        stats["outside_roi"] = total - int(changed[rect].sum())
    return stats


def _deterministic(a, b, elapsed_us):
    """Count different channel counts AND trains, from fresh zero phase."""
    count_change = np.zeros(len(a), dtype=bool)
    time_change = np.zeros(len(a), dtype=bool)
    # Restrict to changed channels upstream. Every kth spike of a constant
    # positive rate arrives at ceil(k * 1_000_000 / rate) microseconds.
    if len(a):
        with np.errstate(divide="ignore"):
            k = 1
            while True:
                ta = np.ceil((k * 1e6) / a)
                tb = np.ceil((k * 1e6) / b)
                seen_a, seen_b = ta <= elapsed_us, tb <= elapsed_us
                if not (seen_a | seen_b).any():
                    break
                count_change |= seen_a != seen_b
                time_change |= (seen_a | seen_b) & (ta != tb)
                k += 1
    return int(count_change.sum()), int(time_change.sum())


def _pair(fa, fb, ra, rb, hz, elapsed_us):
    changed = ra != rb
    a, b = ra[changed].astype(np.float64), rb[changed].astype(np.float64)
    delta = np.abs(a-b)
    counts, trains = _deterministic(a, b, elapsed_us)
    # For equal priors and ideal independent Poisson channels with unknown
    # random draws, squared Bhattacharyya affinity is exp(-d). Cauchy-Schwarz
    # gives TV <= sqrt(1-exp(-d)), hence P(correct) <= (1+TV)/2. No access
    # to the seed, linked history, or feedback. This is not a measured score.
    seconds = elapsed_us / 1e6
    d = float(np.sum((np.sqrt(a)-np.sqrt(b))**2)) * seconds
    # ON/OFF is silent on its first frame. Compare the transition fa -> fb
    # with a stationary fa -> fa, retaining float32 subtraction before gain.
    expected = float((np.abs(fa-fb)*hz).sum(dtype=np.float64)) * seconds
    return dict(changed_channels=len(a), l1_hz=float(delta.sum()),
                max_delta_hz=float(delta.max(initial=0)),
                deterministic_count_channels=counts, deterministic_train_channels=trains,
                poisson_upper=(1 + math.sqrt(-math.expm1(-d))) / 2,
                on_off_expected_spikes=expected)


def _contrast(vectors, count, hz, elapsed_us):
    rates = [x*hz for x in vectors]
    unique = len({v.tobytes() for v in rates[:count]})
    pairs = [dict(i=i, j=j, **_pair(vectors[i], vectors[j], rates[i], rates[j], hz, elapsed_us))
             for i, j in combinations(range(count), 2)]
    # Distinct experimental conditions, equally weighted, one observation per
    # condition. This ceiling applies only to their exact first-batch rates.
    result = dict(unique_rates=unique, ceiling=unique/count, pairs=pairs)
    if len(rates) > count:
        cross = np.array([[np.abs(a.astype(np.float64)-b).sum() for b in rates[count:]]
                          for a in rates[:count]])
        matched = np.diag(cross).copy()
        np.fill_diagonal(cross, np.inf)
        margins = np.concatenate([cross.min(axis=1)-matched, cross.min(axis=0)-matched])
        result.update(matched_hz=matched.tolist(), margins_hz=margins.tolist(),
                      positive_margins=int((margins > 0).sum()))
    return result


def _runs(frames, count, resolutions, hz, elapsed_us):
    levels = [_luminance(image) for image in frames]
    for n in resolutions:
        encoded = [features(a, n, gray) for a, gray in zip(frames, levels, strict=True)]
        for mode in ("gray", "rgb"):
            vectors = [row[mode] for row in encoded]
            yield dict(resolution=n, mode=mode, model_supported=n in MODEL_SIZES,
                       channels=len(vectors[0]), full=_contrast(vectors, count, hz, elapsed_us))


def audit(paths, repeat=None, roi=None, resolutions=RESOLUTIONS, max_rate_hz=120.0, duration_ms=50.0):
    """Analyze independent images and optionally a second set in matching order."""
    paths = list(paths)
    count = len(paths)
    if count < 2:
        raise ValueError("expected at least two conditions")
    if repeat is not None:
        paths.extend(repeat)
        if len(paths) != 2*count:
            raise ValueError("repeat batch must match the first")
    if not 0 <= max_rate_hz <= 1000 or not 0 < duration_ms <= 50 or not (duration_ms*1000.0).is_integer():
        raise ValueError("expected 0..1000 Hz and a whole number of microseconds in 1..50000")
    resolutions = tuple(resolutions)
    if not resolutions or any(n not in RESOLUTIONS for n in resolutions):
        raise ValueError("invalid resolution")
    frames = [read_ppm(p) for p in paths]
    h, w, _ = frames[0].shape
    if any(im.shape != frames[0].shape for im in frames):
        raise ValueError("all frames must have the same size")
    rect = None
    if roi is not None:
        x, y, width, height = roi
        if not (0 <= x < x+width <= w and 0 <= y < y+height <= h):
            raise ValueError("ROI must fit within frame")
        rect = np.s_[y:y+height, x:x+width]
    ids = [sha256(f"{w},{h}:".encode()+a.tobytes()).hexdigest() for a in frames]
    pixels = [dict(i=i, j=j, **_pixel_stats(frames[i], frames[j], rect))
              for i, j in combinations(range(count), 2)]
    matched = [dict(i=i, **_pixel_stats(frames[i], frames[i+count], rect))
               for i in range(len(frames)-count)]
    # A new model pushes at t=1 and advances through t=duration_us inclusive.
    elapsed_us = int(duration_ms*1000) - 1
    hz = np.float32(max_rate_hz)
    runs = list(_runs(frames, count, resolutions, hz, elapsed_us))
    if rect is not None:
        masked = [frames[0].copy() for _ in frames]
        for dst, src in zip(masked, frames, strict=True):
            dst[rect] = src[rect]
        for row, masked_row in zip(runs, _runs(masked, count, resolutions, hz, elapsed_us), strict=True):
            row["roi_only"] = masked_row["full"]
    return dict(width=w, height=h, images=ids[:count], repeats=ids[count:], roi=roi,
                pixels=pixels, matched_pixels=matched, max_rate_hz=float(hz),
                elapsed_us=elapsed_us, runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--repeat", nargs="+", type=Path)
    parser.add_argument("--roi", nargs=4, type=int, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--resolutions", nargs="+", type=int, default=RESOLUTIONS)
    parser.add_argument("--max-rate-hz", type=float, default=120.0)
    parser.add_argument("--duration-ms", type=float, default=50.0)
    print(json.dumps(audit(**vars(parser.parse_args())), allow_nan=False, indent=2))
