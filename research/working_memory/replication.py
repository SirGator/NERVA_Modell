"""Fresh replications of the two-reader experiment and fixed gap triggers."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import numpy as np
from .capture import process, validate
from .focus import center, controls, present, protocol
from .model import Register, classify, signals, traces
from .score import trials
from .score_focus import evaluate, metrics, raw
from .stimuli import Display, digest, read, require, write

THRESHOLDS = {"population": 174080, "receptors": 292037}
RUNS = (1001, 1003, 1005)


def requests(scores, threshold):
    top = np.sort(scores, axis=1)[:, -2:]
    return np.flatnonzero(top[:, 1] - top[:, 0] <= threshold).tolist()


def check_thresholds(folder, policy):
    data = signals(folder / "observed.jsonl")
    learned = read(policy)
    for source, threshold in THRESHOLDS.items():
        scores = classify(data, 100000, source, learned[source])
        require(
            len(requests(scores, threshold)) == 82 and len(requests(scores, threshold - 1)) < 82,
            "wrong calibration",
        )


def probes(binary, folder, policy, out):
    spec = read(folder / "plan.json")
    require(spec["core"] in RUNS and spec == protocol(spec["core"]), "unexpected replica")
    n = spec["n"]
    controls(binary, folder, folder / "observed.jsonl", out)
    learned = read(policy)
    data = signals(folder / "observed.jsonl")
    display = {f: Display(f) for f in ("mono", "sans")}
    for source, threshold in THRESHOLDS.items():
        scores = classify(data, n, source, learned[source])
        selected = requests(scores, threshold)
        print(source, len(selected), flush=True)
        path = out / (source + ".jsonl")
        require(not path.exists(), "existing probe stream")
        tmp = path.with_suffix(".part")
        with tmp.open("x") as f, process(binary, n, spec["core"] + 1) as step:
            for i in selected:
                ppm = center(present(display, spec["frames"][i]))
                row = step(ppm)
                row.update(image=digest(ppm), index=i)
                print(json.dumps(row, separators=(",", ":")), file=f)
        tmp.rename(path)


def score(folder, output, policy, original, lesson, out):
    evaluate(folder, output, policy, original, lesson, out)
    learned = read(policy)
    spec = read(folder / "plan.json")
    n = spec["n"]
    data = signals(folder / "observed.jsonl")
    display = {f: Display(f) for f in ("mono", "sans")}
    cases = read(out / "cases.json")
    baseline = read(out / "report.json")
    extra = {k: baseline["extra"] if k in ("active", "repeat", "random") else 0 for k in cases}
    for source, threshold in THRESHOLDS.items():
        scores = classify(data, n, source, learned[source])
        selected = requests(scores, threshold)
        observed = []
        for j, (i, row) in enumerate(
            zip(selected, traces(output / (source + ".jsonl")), strict=True)
        ):
            validate(row, n, 4 * j)
            require(
                row["index"] == i
                and row["image"] == digest(center(present(display, spec["frames"][i]))),
                "incorrect second view",
            )
            observed.append(raw(row))
        if observed:
            scores[selected] = classify(np.stack(observed), n, source, learned[source])
        register = Register(learned[source]["routes"])
        tag = source + "_gap"
        cases[tag] = trials(spec, [register.step(row) for row in scores])
        extra[tag] = len(observed)
    result = {}
    for tag, records in cases.items():
        details, group = metrics(records, spec["tasks"])
        result[tag] = dict(extra=extra[tag], group=group.tolist(), exact=details["both"]["exact"])
    write(out / "groups.json", dict(core=spec["core"], results=result))


def combine(first, second, third, out):
    group = defaultdict(list)
    extras = defaultdict(list)
    terms = []
    for core, path in zip(RUNS, [first, second, third], strict=True):
        report = read(path / "groups.json")
        require(report["core"] == core, "wrong replica order")
        terms.extend(
            t["word"] for t in protocol(core)["tasks"] if t["hint"] == "%" and t["face"] == "mono"
        )
        for tag, data in report["results"].items():
            group[tag].append(data["group"])
            extras[tag].append(data["extra"])
    draws = np.random.default_rng(9914).integers(60, size=(3, 2000, 60))
    active = np.array(group["active"])
    result = {}
    for tag, arrays in group.items():
        g = np.array(arrays)
        require(g.shape == (3, 60, 2, 3) and np.isin(g, [0, 1]).all(), "incomplete trial groups")
        diff = active - g
        within = diff.mean(axis=(2, 3))[np.arange(3)[:, None, None], draws]
        result[tag] = dict(
            extra=extras[tag],
            runs=g.sum(axis=(1, 2, 3)).tolist(),
            by_font=g.sum(axis=(0, 1, 3)).tolist(),
            by_role=g.sum(axis=(0, 1, 2)).tolist(),
            exact=int(g.sum()),
            all_six=int(g.all(axis=(2, 3)).sum()),
            difference=float(diff.mean()),
            interval=np.quantile(within.mean(axis=(0, 2)), [0.025, 0.975]).tolist(),
            gained=int((diff > 0).sum()),
            lost=int((diff < 0).sum()),
        )
        x = result[tag]
        print(
            tag,
            x["runs"],
            x["exact"],
            x["by_font"],
            sum(extras[tag]),
            [round(100 * k, 2) for k in x["interval"]],
            flush=True,
        )
    write(
        out,
        dict(
            results=result,
            unique=len(set(terms)),
            overlap=len(set(terms) & {t["word"] for t in protocol()["tasks"]}),
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    definitions = (
        (check_thresholds, "folder policy"),
        (probes, "binary folder policy out"),
        (score, "folder output policy original lesson out"),
        (combine, "first second third out"),
    )
    for fn, names in definitions:
        sub = subs.add_parser(fn.__name__)
        for name in names.split():
            sub.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f, _ in definitions}[opt.pop("action")](**opt)
