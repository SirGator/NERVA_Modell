"""Audit learning inside the timing tissue from physical input trains and output spikes."""

import random
from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.audit_temporal import observed
from sensory_organization.trials import read

from .audit_orienting import audit as replay
from .audit_time_gate import settings
from .audit_time_suppression import SEEDS, check_design
from .clock_replay import FIELD
from .cohort import records

NAMES = {
    "fixed",
    "input",
    "inner",
    "silent",
    "together",
    "h1",
    "h2",
    "h3",
    "h4",
    "h6",
    "h8",
    "h16",
    "cut",
    "wide",
    "clusters",
    "layers",
    "both12",
    "input12",
    "fixed12",
    "both13",
    "input13",
    "fixed13",
}
MODES = ["nominal", "lead22", "split22", "sweep22", "abort2"]


def expected(name):
    if name not in NAMES:
        raise ValueError("unexpected relay treatment")
    clock = settings("tissue")
    cfg = clock["onset"]
    cfg.update(
        parts=int(name[1:]) if name.startswith("h") else 4,
        bridges=0 if name in ("cut", "h1") else 4 if name == "wide" else 2,
        shape=name if name in ("clusters", "layers") else "mixed",
        drive=0.82,
        paired_relay=True,
        learn_inner=not name.startswith(("fixed", "input")),
        learn_input=not name.startswith("fixed") and name != "inner",
    )
    gain = 0.12 if name.endswith("12") else 0.13 if name.endswith("13") else 0.10
    cfg["suppression"]["strength"] = gain
    return clock, name if name in ("silent", "together") else "split"


def flashes(seed, index, mode):
    if mode == "silent":
        return {}
    if mode not in ("split", "together"):
        raise ValueError("unexpected exposure")
    rng = random.Random(f"flash/{seed}/{index}")
    raw = {}
    for j, k in enumerate(rng.sample(range(128), 20)):
        t = 181 if mode == "split" and j >= 10 else 1
        raw[t] = raw.get(t, 0) | 1 << k
    return raw


def verify_exposure(meta, z, base, counts):
    mode = meta["spec"]["timing_exposure"]
    for i, (trial, reduced, boundary) in enumerate(
        zip(z["training"][96:], base["training"][96:], z["boundaries"][96:], strict=True)
    ):
        events = observed(trial)
        raw = {t: (b >> 675) & FIELD for t, b in events.items() if b >> 675 & FIELD}
        if (
            raw != flashes(meta["seed"], i, mode)
            or any(b >> 931 & 63 for b in events.values())
            or observed(reduced) != {1: 1 << 674}
            or any(trial["changes"][:3])
            or boundary["changed"]
            or boundary["removed"]
        ):
            raise ValueError("different flash sequence or downstream activity")
        counts["exposures"] += 1
        counts["input_updates"] += trial["changes"][3]
        counts["recurrent_updates"] += trial["changes"][4]


def audit(rows, x, seeds=SEEDS, names=NAMES, modes=MODES):
    def checked():
        for row in rows:
            meta = row["description"]
            spec = meta["spec"]
            clock, mode = expected(meta["name"])
            if (
                "timing_probe" in spec
                or spec.get("fragment") != 3
                or spec.get("timing_exposure") != mode
            ):
                raise ValueError("timing target or exposure changed")
            check_design(row, clock, modes, lessons=192)
            a, b = [r["response"]["tests"] for r in row["records"]]

            def upstream(t):
                return [(at, bits >> 675) for at, bits in observed(t).items() if bits >> 675]

            if any(upstream(u) != upstream(v) for u, v in zip(a, b, strict=True)):
                raise ValueError("timing traces depend on the demonstrated meaning")
            yield row

    return replay(checked(), x, seeds, names, extra_lessons=verify_exposure)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
