"""Directional residuals between matched native projections, retaining single precision."""

from statistics import mean

import numpy as np

from .retention import GROUPS


def difference(a, b):
    # The Rust archive prints the shortest decimal that round-trips to f32.
    # Measure distances in double precision only after recovering those values.
    def native(values):
        x = np.asarray(values, dtype=np.float32)
        if x.shape != (3, 4096) or not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
            raise ValueError("invalid contact array")
        return x.astype(float)

    return native(a) - native(b)


def magnitude(basis, delta):
    norm = float(np.linalg.norm(basis))
    length = float(np.linalg.norm(delta))
    if not norm:
        raise ValueError("undefined reference direction")
    dot = float(np.dot(basis, delta))
    return {
        "relative": length / norm,
        "projection": dot / (norm * norm),
        "cosine": dot / (norm * length) if length else None,
        "distinct": int(np.count_nonzero(delta)),
        "maximum": float(np.abs(delta).max()),
    }


def compare(a, b, groups):
    pairs = list(zip(a["trajectory"] + [a], b["trajectory"] + [b], strict=True))
    ref = difference(pairs[0][0]["weights"], pairs[0][1]["weights"])
    out = []
    for left, right in pairs:
        if left.get("step") != right.get("step"):
            raise ValueError("measurements at different times")
        delta = difference(left["weights"], right["weights"])
        entry = {
            "different_trials": sum(
                x != y for x, y in zip(left["tests"], right["tests"], strict=True)
            )
        }
        for name, base, row in zip(GROUPS, ref, delta, strict=True):
            if name in groups:
                entry[name] = magnitude(base, row)
            elif np.any(row):
                raise ValueError(("changed comparison pathway", name))
        out.append(entry)
    return out


def describe(rows, fields):
    result = {}
    for field in fields:
        values = [x[field] for x in rows]
        directions = [r["cosine"] for r in values if r["cosine"] is not None]
        result[field] = {
            "identical": sum(r["distinct"] == 0 for r in values),
            "relative": mean(r["relative"] for r in values),
            "projection": mean(r["projection"] for r in values),
            "max_contact": max(r["maximum"] for r in values),
            "cosine": mean(directions) if directions else None,
            "distinct": sum(r["distinct"] for r in values),
        }
    return result | {
        "identical_trials": sum(r["different_trials"] == 0 for r in rows),
        "different_trials": sum(r["different_trials"] for r in rows),
        "identical_weights": sum(all(r[f]["distinct"] == 0 for f in fields) for r in rows),
    }
