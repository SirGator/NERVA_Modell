"""Audit new images in presentation order, including visually indistinguishable pairs."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read

from .audit_selectivity import assess
from .cohort import records

THRESHOLDS = {
    "legacy": (0.235, 0.380),
    "single": (0.295, 0.440),
    "broad": (0.290, 0.435),
    "focal": (0.240, 0.385),
    "paired": (0.260, 0.405),
}
PANELS = {31200: "adklotv", 31240: "benpqsz"}
INDEX = "imcxhry"
VIEWS = ("base", "zoom", "font", "zoom2", "joint", "bold")


def banks(retina):
    result = {}
    for row in retina:
        d = row["description"]
        v = VIEWS[d["seed"]]
        name = d["name"]
        data = row["records"][0]["response"]["tests"]
        for offset, alphabet in enumerate(PANELS.values()):
            bank = result.setdefault((alphabet, name), {})
            if (v, "-") in bank or data[16]["cue"]:
                raise ValueError("duplicate view or nonempty background")
            bank[v, "-"] = 0
            indices = [*range(7 * offset, 7 * (offset + 1)), 14, 15]
            for label, i in zip(INDEX + "wg", indices, strict=True):
                values = data[i]["cue"]
                if len(set(values)) != 24 or values != sorted(set(values)):
                    raise ValueError("missing or duplicate electrode")
                bank[v, label] = sum(1 << p for p in values)
    if set(result) != set(product(PANELS.values(), THRESHOLDS)) or any(
        len(b) != 60 for b in result.values()
    ):
        raise ValueError("incomplete measurement")
    return result


def audit(rows, x, retina):
    signals = banks(retina)
    counts = Counter()
    todo = {(first + i, k) for first in PANELS for i in range(35) for k in THRESHOLDS}
    if set(x["groups"]) != set(PANELS.values()) or x["selected"] != "paired":
        raise ValueError("changed primary comparison")
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        todo.remove((n, k))
        first = 31200 if n < 31240 else 31240
        group = PANELS[first]
        spec = meta["spec"]
        config = spec["config"]
        if (
            spec["retina"] != k
            or spec["program"] != "SS"
            or (config["low"], config["high"]) != THRESHOLDS[k]
        ):
            raise ValueError("different layout, demonstration count or thresholds")
        rates, hits = assess(row, counts, first, signals=signals[group, k], ordered=True)
        reference = x["groups"][group]
        assert_equal(rates, reference["starts"][str(n)][k])
        if hits != reference["by_sign"][str(n)][k]:
            raise ValueError("different per-sign result")
    if todo:
        raise ValueError("missing trial")
    primary = []
    for first, group in PANELS.items():
        ref = x["groups"][group]
        assignment = {str(i): "".join(v) for i, v in enumerate(combinations(INDEX, 4), first)}
        if ref["assignments"] != assignment or set(ref["starts"]) != set(assignment):
            raise ValueError("different rotation")
        metrics = ref["means"]
        for k in THRESHOLDS:
            aggregate = {m: mean(ref["starts"][n][k][m] for n in assignment) for m in metrics[k]}
            assert_equal(aggregate, metrics[k])
        delta = {
            m: metrics["paired"][m] - metrics["legacy"][m]
            for m in ("balanced", "familiar", "novel", "full", "familiar_exact", "novel_exact")
        }
        assert_equal(delta, x["means"][group])
        primary.append(delta["balanced"])
    if x["passed"] != (round(min(primary), 12) > 0.05):
        raise ValueError("wrong conclusion")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--retina", type=Path, default=Path(__file__).parent / "results" / "glyph-field.jsonl.xz"
    )
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.retina)))
