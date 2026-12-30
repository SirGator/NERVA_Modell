"""Audit both neural layers from raw frames and all comparisons with uncontaminated references."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.audit_foreground import archive
from sensory_organization.inputs import TEST, TRAIN
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .cohort import batches, records
from .spatial import measure
from .support_replay import Supported

DESIGN = {
    "relay": (1.0, 0.0, False, False),
    "one": (0.96, 0.08, True, False),
    "two": (0.88, 0.08, True, False),
    "learn": (0.88, 0.08, True, True),
    "core": (0.88, 0.08, False, False),
    "three": (0.8, 0.08, True, False),
}
TRIALS = {
    "still": (),
    "move": (),
    "off": (-20497,),
    "on": (20497,),
    "two_off": (-20497, -20498),
    "two_on": (20497, 20498),
    "known_off": (),
    "known_on": (),
    "three": (20497, 20498, 21777),
    "line": (20497, 20498, 20499),
    "mixed": (20497, 20498, -21777),
    "square": (20497, 20498, 21777, 21778),
}


def expected(name):
    c, l, r, w = DESIGN[name]
    return 0.1, {"center": c, "lateral": l, "restore": r, "learn": w}


def replay(view, name, z, totals, trials=TRIALS, settings=expected, *, dual=False):
    model = Supported(z, z["settings"])
    veto, support = settings(name)
    if (
        model.layout != "paired"
        or z["settings"].get("secondary_local", False) != dual
        or not same_config(support, model.settings)
        or abs(z["settings"]["alignment"]["veto"] - veto) > 1e-7
    ):
        raise ValueError("unapproved wiring")
    h = archive("stimuli")[view, "h"]["changes"]
    (train,) = z["exposure"]
    model.frame(h, train, True)
    model.check_weights(z)
    col, row = min((p % 1280, p // 1280) for p, rgb in h if min(rgb) <= -48)
    anchor = col + row * 1280 + 1
    panel = {}
    groups = product(trials, "imcxhrywg")
    for (mode, k), trace in zip(groups, z["tests"][:-2], strict=True):
        base = archive("still")[view, k]["changes"]
        delta = 0 if mode == "still" else 1 - 1280
        data = (
            base
            if mode in ("still", "line", "square", "mixed", "quiet7", "quiet8")
            or mode.startswith("rest")
            else archive("stimuli")[view, k]["changes"]
        )
        distractors = trials[mode]
        if callable(distractors):
            distractors = distractors(anchor)
        if mode in ("known_off", "known_on"):
            sign = 1 if mode == "known_on" else -1
            distractors = (sign * anchor, sign * (anchor + 1280))
        image = [(p + delta, rgb) for p, rgb in data]
        image.extend((abs(t) - 1, [255 if t > 0 else -255] * 3) for t in distractors)
        model.frame(image, trace)
        expected = [p + 1 for p, color in base if color[0] >= 48]
        electrodes = measure(expected, "paired")
        if dual:
            electrodes.extend(128 + j for j in measure(expected, "legacy"))
        target = sorted(p + delta for p in expected)
        passed = trace["supported"]
        panel[mode + "-" + k] = {
            "aligned": sorted(trace["signal"]) == sorted(target + list(distractors)),
            "pixels": len(target),
            "lost": sum(p not in passed for p in target),
            "added": sum(p not in target for p in passed),
            "field": target == passed,
            "exact": trace["cue"] == electrodes,
            "shared": sum(i in electrodes for i in trace["cue"]),
        }
    model.frame([], z["tests"][-2])
    model.frame(archive("still")[view, "i"]["changes"], z["tests"][-1])
    totals.update(model.counts)
    return panel


def audit(rows, estimates, design=DESIGN, trials=TRIALS, settings=expected, *, dual=False):
    totals = Counter()
    groups = {}
    table = {k: {mode: Counter() for mode in trials} for k in design}
    for view, (index, block) in zip(TRAIN + TEST, batches(rows), strict=True):
        if index != len(groups) or len(block) != len(design):
            raise ValueError("wrong order or layout count")
        ref = None
        residuals = {}
        panel = {}
        for row in block:
            k = row["description"]["name"]
            (record,) = row["records"]
            z = record["response"]
            before = (
                z["cells"],
                z["contacts"],
                z["pixels"],
                z["weights"],
            )
            if ref is None:
                ref = before
            if ref != before:
                raise ValueError("unequal drive or budget")
            actual = [item["signal"] for item in z["exposure"] + z["tests"]]
            if residuals.setdefault(settings(k)[0], actual) != actual or k in panel:
                raise ValueError("different residuals or duplicate measurement")
            panel[k] = replay(view, k, z, totals, trials, settings, dual=dual)
            for label, numbers in panel[k].items():
                table[k][label.rsplit("-", 1)[0]].update(numbers)
        groups[view] = panel
    if estimates != {"views": groups, "means": table}:
        raise ValueError("audit disagrees")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates)))
