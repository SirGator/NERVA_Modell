"""Evaluate the two cursor recordings on forks of one learned retinal field."""

import json
import subprocess
from statistics import mean

from .foreground import (
    INDICES,
    KEYS,
    VIEWS,
    active,
    compress,
    metrics,
    raw,
    run,
    setting,
)
from .temporal import same_config
from .trials import NOVEL, bank, digest, encode

REVISION = "6094fc709e0f7d532131705139853d12c65526a3"
SOURCES = ("stimuli", "still")


def condition(letters="hry", meaning="moving", both=True, minimum=16, **kwargs):
    spec = setting(letters, onset={"minimum": minimum, "both": both}, **kwargs)
    return {"letters": letters, "history": meaning, "settings": spec["settings"]}


def designs():
    return {
        "both": condition(),
        "either": condition(both=False),
        "fixed": condition(rate=0.0),
        "cut": condition(feedback="cut"),
        "point": condition(neighbor=0.0),
        "still": condition(meaning="still"),
        "still_either": condition(meaning="still", both=False),
        "mixed": condition(meaning="mixed"),
        "mixed_either": condition(meaning="mixed", both=False),
        "after": condition(meaning="after"),
        "before": condition(meaning="before"),
        "weak": condition(minimum=1),
        "strong": condition(minimum=64),
        "tighter": condition(minimum=128),
        "high": condition(minimum=192),
        "one": condition("h"),
        "twice": condition("hr"),
    }


def job(index, spec, *, permitted="hry"):
    view = VIEWS[index]
    letters = spec["letters"]
    if not letters or set(letters) - set(permitted):
        raise ValueError("background must be learned before the six target signs")
    moving, still = ([raw(s)[view, k] for k in letters] for s in SOURCES)
    schedule = {
        "moving": moving,
        "still": still,
        "before": still + moving,
        "after": moving + still,
        "mixed": [x for pair in zip(moving, still, strict=True) for x in pair],
    }
    return {
        "width": 1280,
        "height": 800,
        "settings": spec["settings"],
        "exposure": schedule[spec["history"]],
        "tests": [raw(s)[view, k] for s in SOURCES for k in KEYS],
    }


def capture(binary, index, spec, *, permitted="hry"):
    req = job(index, spec, permitted=permitted)
    raw = subprocess.run(
        [binary, "--foreground"], input=encode(req) + b"\n", check=True, stdout=subprocess.PIPE
    )
    records = [{"request": digest(req), "response": compress(json.loads(raw.stdout))}]
    check(index, spec, records, permitted=permitted)
    return records


def check(index, spec, records, *, permitted="hry"):
    req = job(index, spec, permitted=permitted)
    (record,) = records
    r = record["response"]
    if record["request"] != digest(req) or not same_config(req["settings"], r["settings"]):
        raise ValueError("incorrect signed onset setting")
    n = len(r["pixels"])
    if len(r["weights"]) != 2 * n or r["cells"] != 4 + 8 * n:
        raise ValueError("wrong number of onset or sensory neurons")
    for group in ("exposure", "tests"):
        for inp, frame in zip(req[group], r[group], strict=True):
            if not inp and any(frame.values()):
                raise ValueError("nonempty blank stimulus")
            if group == "tests" and frame["changes"]:
                raise ValueError("late change")
            cells = active(frame)
            if cells.bit_length() > r["cells"] or bool(cells & 2) != bool(inp):
                raise ValueError("invalid input pulse")
    if spec["settings"]["rate"] == 0 or spec["settings"]["feedback"] == "cut":
        for i, s in enumerate(SOURCES):
            for k, x in zip(KEYS, r["tests"][10 * i : 10 * i + 10], strict=True):
                if tuple(x["cue"]) != bank(s)[VIEWS[index], k]:
                    raise ValueError("control does not reproduce original recording")
    return r


def describe(rows):
    by_view = {}
    references = {}
    for row in rows:
        meta = row["description"]
        i, k = meta["seed"], meta["name"]
        r = check(i, meta["spec"], row["records"])
        view = VIEWS[i]
        if k in ("both", "mixed", "before", "after"):
            initial = (r["pixels"], r["weights"], r["tests"])
            if references.setdefault(view, initial) != initial:
                raise ValueError("single-polarity exposure affected dual-triggered learning")
        by_view.setdefault(view, {})[k] = {
            source: metrics(view, {"tests": r["tests"][j * 10 : j * 10 + 10]})
            for j, source in enumerate(SOURCES)
        }
    means = {
        k: {
            s: {metric: mean(by_view[v][k][s][metric] for v in VIEWS) for metric in result}
            | {"new": mean(by_view[v][k][s]["exact"] for v in NOVEL)}
            for s, result in pair.items()
        }
        for k, pair in by_view[VIEWS[0]].items()
    }
    return {"views": by_view, "means": means}


if __name__ == "__main__":
    run(INDICES, designs(), describe, REVISION, capture, check)
