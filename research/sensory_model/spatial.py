"""Independently project the signed retinal output to one or two spatial electrode maps."""

from functools import cache
from itertools import product

import numpy as np

from sensory_organization.audit_foreground import compact
from sensory_organization.foreground import KEYS, VIEWS, raw
from sensory_organization.trials import bank

LAYOUTS = ("legacy", "single", "broad", "focal", "paired")


def measure(signal, layout, width=1280):
    if layout not in LAYOUTS or not width > 0:
        raise ValueError("unknown measurement or image width")
    if layout == "legacy":
        return compact(signal, width)
    if not signal:
        return []
    addresses = np.array(signal, dtype=np.int64)
    ix = np.abs(addresses) - 1
    if np.min(ix) < 0 or len(set(ix)) != len(ix):
        raise ValueError("a physical pixel fired twice or has no address")
    y, x = np.divmod(ix, width)
    xy = np.column_stack([x - x.min(), y - y.min()])
    extent = xy.max(axis=0)
    center = xy.mean(axis=0)
    spread = xy.std(axis=0)
    scales = 2 / np.where(spread > 0, spread, 2)
    top = []
    maps = (
        ["single"]
        if layout == "single"
        else ["broad", "focal"]
        if layout == "paired"
        else [layout] * 2
    )
    for j, key in enumerate(maps):
        height, limit = (16, 24) if key == "single" else (8, 12)
        scale = 9.6 / (1 + extent.max()) if key == "single" else scales
        axis = center if key == "focal" else extent / 2
        coord = (xy - axis) * scale + np.array([3.5, (height - 1) / 2])
        iy, ix = np.indices((height, 8))
        bins = np.column_stack([ix.ravel(), iy.ravel()])
        d = np.abs(coord[:, None, :] - bins[None, :, :])
        if key == "focal":
            mass = np.maximum(0, 1 - d).prod(axis=2)
        else:
            mass = np.exp(-np.square(d).sum(axis=2) / 0.72)
        mass[addresses < 0] = mass[addresses < 0, ::-1]
        tally = np.floor(mass * 1e9 + 0.5).astype(np.int64).sum(axis=0)
        order = np.argsort(-tally, kind="stable")[: min(limit, len(signal))]
        top.extend(int(i + 64 * j) for i in order if tally[i])
    return sorted(top)


def signed(image):
    return [(p + 1) * (1 if c[0] > 0 else -1) for p, c in image if abs(c[0]) >= 48]


@cache
def picture_bank(layout):
    if layout == "legacy":
        return bank("still")
    return {
        (v, k): tuple(measure(signed(raw("still")[v, k]), layout)) for v, k in product(VIEWS, KEYS)
    }
