"""Resume the same visual experiment at nine counter-training lengths and fork the return."""

from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.temporal import inspect, pack
from sensory_organization.trials import digest

from .cohort import batches, run
from .exchange import PAIRS
from .model import compute
from .persistence import SEEDS, designs
from .persistence import request as schedule
from .reacquisition import PANEL, measures
from .retention import verify_limits

REVISION = "300f5fb8def7f9297f7ed22dbf7901800a7e4be4"
COUNTER = (96, 192, 288, 384, 480, 576, 768, 1152, 1344)
BACK = (0, 72, 84, 96, 108, 120)
CYCLE = 4704


def commands(setup):
    start = 0
    lessons = setup["lessons"]
    path = lessons[CYCLE : CYCLE + BACK[-1]]
    if len(path) != 120:
        raise ValueError("incomplete return sequence")
    for count in COUNTER:
        stop = 96 + count
        prefix = setup | {"lessons": lessons[start:stop], "observe": []}
        back = setup | {"lessons": path, "observe": [stop + t for t in BACK[1:-1]]}
        yield count, prefix, back
        start = stop


def measure(binary, setup, folder):
    previous = None
    items = []
    for count, prior, back in commands(setup):
        out = folder / str(count)
        data = pack(compute(binary, "--timed-visual", prior, load=previous, save=out))
        branch = pack(compute(binary, "--timed-visual", back, load=out))
        items.append(
            {
                "count": count,
                "prior": data,
                "branch": branch,
                "inputs": [digest(prior), digest(back)],
            }
        )
        previous = out
    return items


def verify(setup, r, offset):
    expected = setup["observe"]
    if any(k in r for k in ("exchange", "retrieval")):
        raise ValueError("unapproved change of contacts")
    # The loaded graph keeps the absolute clock. Check every boundary
    # before using a relative step number for the local consistency check.
    if [v["step"] for v in r["boundaries"]] != list(
        range(offset + 1, offset + len(setup["lessons"]) + 1)
    ):
        raise ValueError("incorrect absolute lesson numbers")
    check = r | {"boundaries": [b | {"step": b["step"] - offset} for b in r["boundaries"]]}
    verify_limits(setup, check)
    measured = []
    for step, record in zip(expected, r.get("trajectory", []), strict=True):
        if record["step"] != step:
            raise ValueError("missing observation")
        probe = {k: r[k] for k in ("seed", "cells", "contacts", "timed_visual")}
        measured.append(inspect(setup | {"lessons": []}, probe | record | {"training": []}))
    return measured + [inspect(setup, r)]


def check(n, spec, records):
    histories = []
    for w, data in zip((0, 1), records, strict=True):
        offset = 0
        setup = schedule(n, w, spec)
        observations = []
        for (c, a, b), row in zip(commands(setup), data, strict=True):
            if c != row["count"] or row["inputs"] != [digest(a), digest(b)]:
                raise ValueError("unexpected practice order")
            initial = verify(a, row["prior"], offset)
            offset = 96 + c
            observations.append(initial + verify(b, row["branch"], offset))
        histories.append(observations)
    ref = dict(zip(PANEL, setup["probes"], strict=True))
    return {
        str(c): {str(t): measures(n, [r[i][j] for r in histories], ref) for j, t in enumerate(BACK)}
        for i, c in enumerate(COUNTER)
    }


def capture(binary, seed, spec):
    histories = []
    for w in (0, 1):
        with TemporaryDirectory() as folder:
            histories.append(measure(binary, schedule(seed, w, spec), Path(folder)))
    check(seed, spec, histories)
    return histories


def panels(row):
    return [
        row["prior"]["tests"],
        *(r["tests"] for r in row["branch"]["trajectory"]),
        row["branch"]["tests"],
    ]


def difference(first, second):
    out = []
    for i, c in enumerate(COUNTER):
        values = []
        for a, b in zip(first, second, strict=True):
            counts = []
            for x, y in zip(panels(a[i]), panels(b[i]), strict=True):
                counts.append(sum(t != s for t, s in zip(x, y, strict=True)))
            values.append(counts)
        out.append({str(t): [row[j] for row in values] for j, t in enumerate(BACK)})
    return dict(zip(map(str, COUNTER), out, strict=True))


def aggregate(rows, a, b, c, t):
    pairs = [(r["scores"][a][c][t]["correct"], r["scores"][b][c][t]["correct"]) for r in rows]
    shifts = [x.bit_count() - y.bit_count() for x, y in pairs]
    changes = [v for r in rows for v in r["different"][a][c][t]]
    return {
        "previous": sum(x.bit_count() for x, y in pairs),
        "control": sum(y.bit_count() for x, y in pairs),
        "gained": sum((x & ~y).bit_count() for x, y in pairs),
        "lost": sum((y & ~x).bit_count() for x, y in pairs),
        "positive": sum(v > 0 for v in shifts),
        "negative": sum(v < 0 for v in shifts),
        "different_trials": sum(changes),
        "different_pairs": sum(v > 0 for v in changes),
    }


def report(rows):
    starts = {}
    variants = designs()
    for n, block in batches(rows):
        arms = {r["description"]["name"]: r["records"] for r in block}
        if len(arms) != len(block) or set(arms) != set(variants):
            raise ValueError("unmatched return trials")
        scores = {k: check(n, variants[k], v) for k, v in arms.items()}
        contrast = {a: difference(arms[a], arms[b]) for a, b in PAIRS}
        starts[str(n)] = {"scores": scores, "different": contrast}
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("unexpected cohort")
    totals = {
        a: {
            c: {t: aggregate(starts.values(), a, b, c, t) for t in map(str, BACK)}
            for c in map(str, COUNTER)
        }
        for a, b in PAIRS
    }
    return {"starts": starts, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
