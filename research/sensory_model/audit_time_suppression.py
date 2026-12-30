"""Independently reconstruct timing by hemisphere, including the zero and late projections."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_orienting import audit as replay
from .cohort import records

SEEDS = range(31440, 31443)
MODES = ["nominal", "overload", "lead14", "lead15", "lead16", "split16", "sweep", "lead17"]
NAMES = {
    "previous",
    "direct14",
    "direct15",
    "long",
    "zero",
    "late",
    "weak",
    "strong",
    "fixed",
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
}


def expected_clock(name):
    if name not in NAMES:
        raise ValueError("unexpected timing treatment")
    direct = {
        "previous": (13.0, 400.0),
        "direct14": (14.5, 820.0),
        "direct15": (15.02, 940.0),
        "long": (16.25, 4000.0),
    }
    threshold, tau = direct.get(name, direct["long"])
    clock = {
        "threshold": threshold,
        "trigger_tau": tau,
        "drive": 0.4,
        "pulse": 0.87,
        "cancel": 0.87,
        "integration": 1000.0,
        "hold_refractory": 100,
    }
    if name not in direct:
        clock["onset"] = {
            "parts": int(name[1:]) if name.startswith("h") else 4,
            "bridges": 0 if name in ("h1", "cut") else 4 if name == "wide" else 2,
            "shape": name if name in ("layers", "clusters") else "mixed",
            "drive": 0.72,
            "threshold": 1.08,
            "recurrent": 0.04,
            "integration": 400.0,
            "learn_input": name != "fixed",
            "learn_inner": name != "fixed",
            "suppression": {
                "strength": {"zero": 0.0, "weak": 0.05, "strong": 0.14}.get(name, 0.095),
                "delay": 2200 if name == "late" else 900,
            },
        }
    return clock


def check_design(row, clock, modes, *, lessons=96):
    desc = row["description"]
    spec = desc["spec"]
    large = "onset" in clock
    if (
        spec["modes"] != modes
        or spec["config"]["clock"] != clock
        or spec["program"] != "SS"
        or spec["frozen_after"] is not None
        or spec["retrieval"] is not None
        or len(row["records"]) != 2
    ):
        raise ValueError("unexpected timing protocol")
    expected = (1321, 30432) if large else (937, 21984)
    if clock.get("onset", {}).get("paired_relay"):
        expected = (1513, 29664)
    if "inhibitory_copy" in clock:
        expected = (1065, 22880)
    a, b = [r["response"] for r in row["records"]]
    if a["weights"][3:] != b["weights"][3:]:
        raise ValueError("timing contacts depend on the lesson meaning")
    for z in (a, b):
        if (
            len(z["training"]) != lessons
            or ("timing_probe" in z) != ("timing_probe" in spec)
            or ("timing_probe" in z and z["timing_probe"]["plan"] != spec["timing_probe"])
            or not same_config(spec["config"], z["timed_visual"])
            or (z["cells"], z["contacts"]) != expected
            or len(z["weights"]) != (5 if large else 3)
        ):
            raise ValueError("wrong training, settings or budget")


def audit(rows, x, seeds=SEEDS, names=NAMES):
    def checked():
        for row in rows:
            check_design(row, expected_clock(row["description"]["name"]), MODES)
            yield row

    return replay(checked(), x, seeds, names)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
