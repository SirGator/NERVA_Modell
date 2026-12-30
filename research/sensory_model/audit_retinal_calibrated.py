"""Check that changing the motor threshold leaves the learned network and earlier spikes intact."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.audit_temporal import observed
from sensory_organization.trials import read

from .audit_glyph_roles import THRESHOLDS
from .audit_retinal_roles import audit as inspect
from .cohort import records
from .retinal_thresholds import choices, stimulus


def verify(rows, reference, counts, *, thresholds=THRESHOLDS, previous_name=None):
    for row, previous in zip(rows, reference, strict=True):
        info = row["description"]
        name = info["name"]
        low, high = thresholds[name]
        old = previous["description"]
        if (info["seed"], previous_name or name) != (old["seed"], old["name"]):
            raise ValueError("incorrect calibration start")
        cfg = info["spec"]["config"]
        if cfg != old["spec"]["config"] | {"low": low, "high": high}:
            raise ValueError("different configuration")
        for a, b in zip(row["records"], previous["records"], strict=True):
            actual, base = a["response"], b["response"]
            if any(actual[m] != base[m] for m in ("training", "weights", "boundaries")):
                raise ValueError("changed practice or weights")
            expected = choices(stimulus(base), round(1000 * low))
            for trace, ref, selection in zip(
                actual["tests"][:-1], base["tests"][:-1], expected, strict=True
            ):
                x, y = observed(trace), observed(ref)
                if x.get(7901, 0) != y.get(7901, 0):
                    raise ValueError("changed internal output")
                motor = x.get(8101, 0) >> 608 & 0xFFFFFFFF
                pool = [(motor >> shift & 255).bit_count() for shift in range(0, 32, 8)]
                action = (
                    -2
                    if motor == 0
                    else pool.index(max(pool))
                    if pool.count(max(pool)) == 1
                    else -1
                )
                counts["trials"] += 1
                counts["different"] += int(action != selection)
        yield row


def audit(rows, x, retina, baseline):
    counts = {"different": 0, "trials": 0}
    totals = inspect(verify(rows, baseline, counts), x, retina)
    if counts != {"different": 0, "trials": 117600}:
        raise ValueError(("motor predictions disagree with the native panel", counts))
    if x["deviations"] != {k: {} for k in THRESHOLDS}:
        raise ValueError("unexpected discrepancy in the estimates")
    return totals | counts


if __name__ == "__main__":
    directory = Path(__file__).parent / "results"
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--retina", type=Path, default=directory / "retinal-field.jsonl.xz")
    p.add_argument("--baseline", type=Path, default=directory / "retinal-roles.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina), records(a.baseline)))
