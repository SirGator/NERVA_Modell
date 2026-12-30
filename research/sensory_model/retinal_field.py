"""Hold all retinal spikes fixed while varying their compression to 128 electrodes."""

from collections import Counter
from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.foreground import VIEWS, active, compress, raw
from sensory_organization.temporal import same_config
from sensory_organization.trials import digest

from .cohort import batches, run
from .model import compute, field
from .retinal_roles import REVISION
from .spatial import LAYOUTS, measure, picture_bank, signed

SEEDS = list(range(len(VIEWS)))
KEYS = "imcxhrywg"
MODES = ("still", "move", "off", "on")


def designs():
    return {k: {"retina": k} for k in LAYOUTS}


def trial(index, spec):
    view = VIEWS[index]
    items = []
    for mode, c in product(MODES, KEYS):
        if mode == "still":
            frame = raw("still")[view, c]
        else:
            frame = shift(raw("stimuli")[view, c], 1, -1)
            if mode in ("off", "on"):
                frame += [[20496, [-255 if mode == "off" else 255] * 3]]
        items.append(frame)
    job = field([raw("stimuli")[view, "h"]], items + [[], items[0]])
    if spec["retina"] != "legacy":
        job["settings"]["spatial"] = spec["retina"]
    return job


def check(index, spec, records):
    job = trial(index, spec)
    (row,) = records
    r = row["response"]
    if digest(job) != row["request"] or not same_config(job["settings"], r["settings"]):
        raise ValueError("unmatched retinal trial")
    if len(r["exposure"]) != 1 or len(r["tests"]) != len(job["tests"]):
        raise ValueError("different number of images")
    if r["tests"][0] != r["tests"][-1] or any(r["tests"][-2].values()):
        raise ValueError("changed reference or nonempty blank")
    for item in r["exposure"] + r["tests"]:
        if (
            active(item).bit_length() > r["cells"]
            or measure(item["signal"], spec["retina"]) != item["cue"]
        ):
            raise ValueError("different electrode measurement")
    if any(v["changes"] for v in r["tests"]):
        raise ValueError("training on probes")
    return r


def capture(binary, index, spec):
    job = trial(index, spec)
    rows = [{"request": digest(job), "response": compress(compute(binary, "--foreground", job))}]
    check(index, spec, rows)
    return rows


def summary(view, layout, z):
    result = {}
    code = picture_bank(layout)
    for (mode, k), trace in zip(product(MODES, KEYS), z["tests"][:-2], strict=True):
        expected = {t - (1279 if mode != "still" else 0) for t in signed(raw("still")[view, k])}
        if mode in ("off", "on"):
            expected.add(20497 if mode == "on" else -20497)
        ref = set(code[view, k])
        observed = set(trace["cue"])
        result[mode + "-" + k] = {
            "pulses": len(observed),
            "shared": len(ref & observed),
            "field": set(trace["signal"]) == expected,
            "exact": ref == observed,
        }
    return result


def shared(record):
    return digest(
        {k: v for k, v in record.items() if k not in ("settings", "tests", "exposure")}
        | {
            p: [{k: v for k, v in q.items() if k != "cue"} for q in record[p]]
            for p in ("exposure", "tests")
        }
    )


def report(rows):
    views = {}
    for n, block in batches(rows):
        if len(block) != len(LAYOUTS) or {a["description"]["name"] for a in block} != set(LAYOUTS):
            raise ValueError("missing field")
        signals = set()
        group = {}
        for row in block:
            meta = row["description"]
            k = meta["name"]
            z = check(n, meta["spec"], row["records"])
            signals.add(shared(z))
            group[k] = summary(VIEWS[n], k, z)
        if len(signals) != 1 or VIEWS[n] in views:
            raise ValueError("changed activation or duplicate view")
        views[VIEWS[n]] = group
    if tuple(views) != tuple(VIEWS):
        raise ValueError("wrong image archive")
    total = {}
    for k in LAYOUTS:
        item = {m: Counter() for m in MODES}
        for z in views.values():
            for case, v in z[k].items():
                item[case.split("-")[0]].update(v)
        total[k] = {h: dict(counts) for h, counts in item.items()}
    return {"views": views, "means": total}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
