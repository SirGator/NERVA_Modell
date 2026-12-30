"""Learn a retinal contrast prediction from unlabelled changes, then test six held-out letters."""

import json
import subprocess
from collections import defaultdict
from functools import cache
from statistics import mean

from sensory_field.inputs import read as archive

from .forecast_search import run
from .inputs import SOURCES, TEST, TRAIN
from .temporal import same_config
from .trials import NOVEL, bank, digest, encode

REVISION = "2ac7da00c836be2710967d42a461f8aa9a273708"
VIEWS = TRAIN + TEST
INDICES = list(range(len(VIEWS)))
HOLDOUT = "imcxwg"
PRESENTED = "hry"
KEYS = HOLDOUT + PRESENTED + "-"


@cache
def raw(source):
    bank(source)  # verify dimensions, raw signed changes and acquisition hash
    _, entries = archive(SOURCES / (source + ".json.gz"))
    if any(len(set(delta)) > 1 for x in entries.values() for _, delta in x["changes"]):
        raise ValueError("the two archives use grayscale contrast")
    return {k: x["changes"] for k, x in entries.items()}


def setting(letters=PRESENTED, source="stimuli", test="stimuli", shift=0, **options):
    return {
        "letters": letters,
        "source": source,
        "test": test,
        "shift": shift,
        "settings": {
            "direct": 1.1,
            "neighbor": 0.17,
            "threshold": 48,
            "rate": 0.3,
            "feedback": "subtract",
        }
        | options,
    }


def designs():
    return {
        "surround": setting(),
        "point": setting(neighbor=0.0),
        "freeze": setting(rate=0.0),
        "cut": setting(feedback="cut"),
        "add": setting(feedback="add"),
        "repeat_h": setting("hhh"),
        "repeat_r": setting("rrr"),
        "repeat_y": setting("yyy"),
        "reverse": setting("yrh"),
        "twice": setting("hr"),
        "high": setting(threshold=220),
        "medium": setting(rate=0.15),
        "slow": setting(rate=0.1),
        "supported": setting(direct=0.6),
        "shift": setting(shift=1),
        "still": setting(source="still", test="still"),
        "still_fixed": setting(source="still", test="still", rate=0.0),
        "mismatch": setting(source="still"),
        "after": setting(test="still"),
    }


def job(index, spec):
    view = VIEWS[index]
    if set(spec["letters"]) & set(HOLDOUT):
        raise ValueError("held-out stimulus in background exposure")
    return {
        "width": 1280,
        "height": 800,
        "settings": spec["settings"],
        "exposure": [
            [[p + spec["shift"], v] for p, v in raw(spec["source"])[view, k]]
            for k in spec["letters"]
        ],
        "tests": [raw(spec["test"])[view, k] for k in KEYS],
    }


def compress(r):
    for frame in r["exposure"] + r["tests"]:
        masks = defaultdict(int)
        for i, t in frame.pop("spikes"):
            if not (0 <= i < r["cells"] and 0 < t <= 64000) or masks[t] & (1 << i):
                raise ValueError("invalid native spike")
            masks[t] |= 1 << i
        frame["events"] = [[t, format(bits, "x")] for t, bits in sorted(masks.items())]
    return r


def capture(binary, index, spec):
    req = job(index, spec)
    raw = subprocess.run(
        [binary, "--foreground"], input=encode(req) + b"\n", check=True, stdout=subprocess.PIPE
    )
    records = [{"request": digest(req), "response": compress(json.loads(raw.stdout))}]
    check(index, spec, records)
    return records


def active(frame):
    cells = 0
    last = 0
    for t, bits in frame["events"]:
        value = int(bits, 16)
        if not (last < t <= 64000 and value > 0 and format(value, "x") == bits) or cells & value:
            raise ValueError("duplicate or misordered spike")
        last = t
        cells |= value
    return cells


def check(index, spec, records):
    (record,) = records
    r = record["response"]
    req = job(index, spec)
    if record["request"] != digest(req) or not same_config(req["settings"], r["settings"]):
        raise ValueError("unexpected retinal exposure")
    pixels = r["pixels"]
    if (
        pixels != sorted(set(pixels))
        or r["cells"] != 2 + 8 * len(pixels) + 2 * int("onset" in spec["settings"])
        or len(r["weights"]) != 2 * len(pixels)
        or any(not 0 <= w <= 1 for w in r["weights"])
    ):
        raise ValueError("unexpected spatial projection")
    fixed = spec["settings"]["rate"] == 0
    if fixed and any(abs(w - 0.0001) > 1e-8 for w in r["weights"]):
        raise ValueError("predictor learned in a frozen condition")
    for group in ("exposure", "tests"):
        for inp, frame in zip(req[group], r[group], strict=True):
            cells = active(frame)
            enabled = bool(inp)
            if onset := spec["settings"].get("onset"):
                limit = 3 * spec["settings"]["threshold"]
                signed = [
                    sum(sign * sum(rgb) >= limit for _, rgb in inp) >= onset["minimum"]
                    for sign in (1, -1)
                ]
                if cells >> (r["cells"] - 2) != signed[0] + 2 * signed[1]:
                    raise ValueError("unexpected sign activity")
                enabled = (all if onset["both"] else any)(signed)
            if cells & 3 != 2 * bool(inp) + enabled or cells.bit_length() > r["cells"]:
                raise ValueError("missing onset or unknown cell")
            if frame["changes"] and (group == "tests" or fixed):
                raise ValueError("unexpected plasticity")
            cue = frame["cue"]
            if cue != sorted(set(cue)) or len(cue) > 24 or any(not 0 <= i < 128 for i in cue):
                raise ValueError("invalid electrode set")
    if any(r["tests"][-1].values()):
        raise ValueError("nonempty blank")
    if fixed or spec["settings"]["feedback"] == "cut":
        for key, f in zip(KEYS, r["tests"], strict=True):
            if tuple(f["cue"]) != bank(spec["test"])[VIEWS[index], key]:
                raise ValueError("the control must reproduce the archived compact input")
    return r


def metrics(view, r):
    values = []
    for k, item in zip(KEYS, r["tests"], strict=True):
        if k not in HOLDOUT:
            continue
        reference = {
            (i + 1) * (1 if c[0] > 0 else -1) for i, c in raw("still")[view, k] if abs(c[0]) >= 48
        }
        correct = set(bank("still")[view, k])
        observed = set(item["signal"])
        coded = set(item["cue"])
        values.append(
            {
                "field": reference == observed,
                "exact": coded == correct,
                "different": len(correct ^ coded),
                "residual": len(reference ^ observed),
                "same_input": coded == set(bank("stimuli")[view, k]),
            }
        )
    return {k: mean(x[k] for x in values) for k in values[0]}


def describe(rows):
    by_view = {}
    for row in rows:
        meta = row["description"]
        i = meta["seed"]
        r = check(i, meta["spec"], row["records"])
        by_view.setdefault(VIEWS[i], {})[meta["name"]] = metrics(VIEWS[i], r)
    means = {
        name: {
            group: {key: mean(by_view[v][name][key] for v in group_views) for key in y}
            for group, group_views in (("all", VIEWS), ("new", NOVEL))
        }
        for name, y in by_view[VIEWS[0]].items()
    }
    return {"views": by_view, "means": means}


if __name__ == "__main__":
    run(INDICES, designs(), describe, REVISION, capture, check)
