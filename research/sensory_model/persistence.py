"""Track behavior and exact synaptic differences over 4,608 matched counter-demonstrations."""

from sensory_organization.temporal import inspect, simulate
from sensory_organization.trials import digest

from .cohort import batches, run
from .exchange import PAIRS, REVISION
from .memory_trace import compare, describe
from .reacquisition import PANEL, measures
from .retention import job, verify_limits
from .reversal import practice

SEEDS = list(range(31050, 31062))
FIELDS = {"rule": ("gate", "prediction"), "motor": ("motor",)}
BLOCKS = (0, 1, 2, 4, 8, 12, 16, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 72, 80, 88, 96)
TIMES = tuple(96 + 48 * k for k in BLOCKS) + tuple(4704 + t for t in (72, 96, 144, 192))


def designs():
    return {
        name: practice(("SS" if i == 0 else letter * 2) + letter * 96 + "SSSS")
        for letter, pair in zip("NM", PAIRS, strict=True)
        for i, name in enumerate(pair)
    }


def request(n, w, spec):
    setup = job(n, w, spec)
    if len(setup["lessons"]) != TIMES[-1]:
        raise ValueError("incomplete practice")
    setup["observe"] = list(TIMES[:-1])
    setup["probes"] = [setup["probes"][i] for i in PANEL]
    return setup


def check(n, spec, records):
    histories = []
    for w, r in zip((0, 1), records, strict=True):
        trial = request(n, w, spec)
        if digest(trial) != r["request"]:
            raise ValueError("changed visual history")
        z = r["response"]
        if "exchange" in z or "retrieval" in z:
            raise ValueError("unexpected treatment")
        verify_limits(trial, z)
        last = inspect(trial, z)
        trainless = {
            k: v for k, v in z.items() if k in ("seed", "cells", "contacts", "timed_visual")
        }
        data = []
        for t, reading in zip(TIMES[:-1], z["trajectory"], strict=True):
            if reading["step"] != t:
                raise ValueError("different observation step")
            data.append(inspect(trial | {"lessons": []}, trainless | reading | {"training": []}))
        histories.append(data + [last])
    ref = job(n, 0, spec)["probes"]
    return {str(t): measures(n, [x[j] for x in histories], ref) for j, t in enumerate(TIMES)}


def capture(binary, seed, spec):
    rows = [simulate(binary, request(seed, w, spec)) for w in range(2)]
    check(seed, spec, rows)
    return rows


def summaries(starts):
    out = {}
    for name, other in PAIRS:
        vals = {}
        for j, t in enumerate(TIMES):
            key = str(t)
            observed = [view[j] for r in starts.values() for view in r["traces"][name]]
            score = {}
            for arm in (name, other):
                masks = [r["scores"][arm][key] for r in starts.values()]
                score[arm] = {h: sum(x[h].bit_count() for x in masks) for h in masks[0]}
            vals[key] = describe(observed, FIELDS[name]) | {"scores": score}
        out[name] = vals
    return out


def report(rows):
    starts = {}
    variants = designs()
    for n, block in batches(rows):
        byname = {r["description"]["name"]: r["records"] for r in block}
        if set(byname) != set(variants) or len(block) != len(variants) or str(n) in starts:
            raise ValueError("unexpected histories")
        scores = {k: check(n, variants[k], v) for k, v in byname.items()}
        traces = {}
        for a, b in PAIRS:
            group = []
            for w in (0, 1):
                left, right = [byname[k][w]["response"] for k in (a, b)]
                group.append(compare(left, right, FIELDS[a]))
            traces[a] = group
        starts[str(n)] = {"scores": scores, "traces": traces}
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("incomplete cohort")
    return {"starts": starts, "means": summaries(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
