"""Audit an outgoing question limit on a frozen copy of a saved RGB network."""

from math import isclose
from struct import pack, unpack

from sensory_organization.visual_routes import questions

from .thresholds import f32

FLOOR = f32(0.0001)


def request(job, cap):
    cfg = job["timed_visual"]
    if (
        "retrieval" in job
        or "threshold_probes" in job
        or "timing_probe" in job
        or not cfg["learn_gate"]
        or not cfg.get("regulator", {}).get("learn")
    ):
        raise ValueError(
            "Die Gewichtsgrenze braucht ein reguliertes Modell ohne weitere Abrufeingriffe."
        )
    degree = 32 if "questions" in cfg.get("dual", {}) else 64
    if type(cap) not in (int, float) or not degree * 0.0001 <= cap <= degree:
        raise ValueError(
            f"Gewichtsgrenze pro Frageelektrode zwischen {degree * 0.0001} und {degree} wählen."
        )
    return job | {"retrieval": {"question": cap}}


def round_down(value):
    """Match the native budget projection for positive f32 weights."""
    rounded = f32(value)
    if rounded <= value:
        return rounded
    bits = unpack("=I", pack("=f", rounded))[0]
    return unpack("=f", pack("=I", bits - 1))[0]


def verify(initial, copied, cap):
    extra = copied["retrieval"]
    before = initial["weights"]
    after = extra["weights"]

    def unchanged(r):
        return {k: v for k, v in r.items() if k not in ("retrieval", "tests")}

    if (
        unchanged(initial) != unchanged(copied)
        or "retrieval" in initial
        or extra["caps"] != {"question": cap}
        or len(before) < 3
        or len(after) != len(before)
        or before[1] != after[1]
        or before[3:] != after[3:]
        or any(len(w) != 4096 for w in (*before[:3], *after[:3]))
    ):
        raise ValueError("Abweichende Netzstände oder geänderte Motor- oder Zeitgewichte.")
    inputs = questions(initial["seed"], initial["timed_visual"].get("dual"))
    pools = [[] for _ in range(256 if inputs else 128)]
    for route, bank in enumerate((0, 2)):
        for i, (old, new) in enumerate(zip(before[bank], after[bank], strict=True)):
            target, source = divmod(i, 128)
            second = inputs and inputs[route][source][target]
            pools[source + (128 if second else 0)].append((old, new))
    changed = limited = 0
    removed = 0.0
    for pool in pools:
        total = sum(old for old, _ in pool)
        active = total > cap
        limited += int(active)
        reserve = len(pool) * FLOOR
        scale = (cap - reserve) / (total - reserve) if active else 1.0
        for old, new in pool:
            expected = FLOOR + (old - FLOOR) * scale
            # Fixed contacts can affect the final f64 rounding at an exact f32 boundary.
            if (
                not FLOOR <= new <= old <= 1
                or (not active and new != old)
                or (
                    active
                    and new != round_down(expected)
                    and not isclose(new, expected, rel_tol=0, abs_tol=1e-14)
                )
            ):
                raise ValueError("Unerwartete Projektion der Fragegewichte.")
            changed += int(new != old)
            removed += old - new
    result = extra["boundary"]
    if (
        result["cells"] != len(pools)
        or result["limited"] != limited
        or result["changed"] != changed
        or not isclose(result["removed"], removed, rel_tol=0, abs_tol=1e-9)
        or type(result["step"]) is not int
        or result["step"] < 0
        or (not changed and copied["tests"] != initial["tests"])
    ):
        raise ValueError("Abweichende Wirkung der Gewichtsgrenze.")
    return result | {"question_cap": cap}
