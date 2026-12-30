"""Audit questions, interrupted prefixes, the complete relay and the full downstream circuit."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_orienting import audit as replay
from .audit_time_suppression import SEEDS, check_design, expected_clock
from .cohort import records

NAMES = {"copy", "accumulate", "idle", "fast", "late", "second", "parallel", "tissue", "strong"}
MODES = ["nominal", "lead16", "lead22", "split22", "sweep22", "lead23", "abort1", "abort2"]


def settings(name):
    if name not in NAMES:
        raise ValueError("unrecognized timing variant")
    cfg = expected_clock("long")
    if name == "parallel":
        return expected_clock("h4")
    if name == "second":
        return cfg | {"inhibitory_copy": {"strength": 0.805, "delay": 900}}
    cfg.update(threshold=22.25, trigger_tau=5000.0, hold_delay=100 if name == "fast" else 330)
    if name in ("tissue", "strong"):
        cfg["onset"] = expected_clock("h4")["onset"]
        if name == "strong":
            cfg["onset"]["suppression"]["strength"] = 0.13
    elif name != "accumulate":
        cfg["inhibitory_copy"] = {
            "strength": 0.0 if name == "idle" else 0.84,
            "delay": 2200 if name == "late" else 900,
        }
    return cfg


def audit(rows, x, seeds=SEEDS, names=NAMES, modes=MODES):
    def checked():
        for row in rows:
            meta = row["description"]
            if meta["spec"].get("fragment") != 3:
                raise ValueError("timing target changed")
            check_design(row, settings(meta["name"]), modes)
            yield row

    return replay(checked(), x, seeds, names)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
