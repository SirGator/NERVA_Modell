"""Blind scoring after all probes. Verify support, activations and experimental balance."""
import argparse
import json
from pathlib import Path
import numpy as np

from .experiment import INPUTS, RATES, GROUPS, SEEDS, TIMES, N, make, require, save


def channels(layout, cue):
    direct = [8*i + x for i, x in enumerate(cue)]
    if layout == "direct":
        return direct
    for k, (a, b) in enumerate(((0,1),(1,2),(2,3),(3,0),(0,2),(1,3))):
        y = cue[b] if layout == "coincidence" else cue[a]
        direct.append(32 + 64*k + 8*cue[a] + y)
    return direct


def metrics(example, layout, labels, data):
    expected = (34, 64, 64, 4) if layout == "direct" else (418, 832, 1600, 10)
    require(tuple(data[k] for k in ("neurons", "plastic", "contacts", "active")) == expected,
            "unexpected number of cells or contacts")
    keys = [channels(layout, cue) for cue in example["probes"]]
    outcome = np.asarray(labels).reshape(4, N)
    require(np.all(outcome.sum(1) == N//2), "unbalanced targets")
    outcome[2] ^= 1
    times, ties, max_error = [], [], 0.
    seen = 0
    for block, training in zip(data["blocks"], example["blocks"], strict=True):
        seen += len(training)
        require(seen == block["seen"], "missing observations")
        weights = np.array(block["weights"]).reshape(-1, 2)
        require(weights.shape == (expected[1]//2, 2) and
                np.all((0 <= weights) & (weights <= 1)), "invalid weights")
        signal = np.array(block["potentials"])
        require(signal.shape == (4*N, 2), "lost probes")
        error = float(np.max(np.abs(weights[keys].sum(1) - signal)))
        require(error < 1e-5, "activation pattern differs from assigned channels")
        max_error = max(max_error, error)
        difference = (signal[:,1] - signal[:,0]).reshape(4, N)
        times.append(((2*outcome - 1)*difference > 0).mean(1))
        ties.append(int((difference == 0).sum()))
    scores = np.array(times).T
    primary = np.array([scores[1,2], scores[0,-1], scores[3,2], scores[2,-1]])
    return dict(primary=float(primary.mean()), parts=primary.tolist(), curve=scores.tolist(),
                ties=ties, max_error=max_error)


def paired_effect(paired, seed):
    draws = np.random.default_rng(seed).integers(len(paired), size=(2000, len(paired)))
    return dict(difference=float(paired.mean()),
                percentile95=np.percentile(paired[draws].mean(1), [2.5, 97.5]).tolist(),
                wins=int((paired > 0).sum()), losses=int((paired < 0).sum()))


def contrast(a, b):
    return paired_effect(np.array([x["primary"] - y["primary"] for x,y in zip(a,b,strict=True)]),6263)


def collect(raw, seeds, inputs, rates):
    tables = {}
    summary = {}
    for seed in seeds:
        example, labels = make(seed)
        record = json.loads((raw/f"{seed}-events.json").read_bytes())
        require(record == json.loads(json.dumps(example)), "changed sequence")
        for layout in inputs:
            for rate in rates:
                data = json.loads((raw/f"{seed}-{layout}-{rate}.json").read_bytes())
                tables.setdefault(f"{layout}.{rate}", []).append(metrics(example,layout,labels,data))
    for key, rows in tables.items():
        means = {k:np.mean([r[k] for r in rows], axis=0).tolist() for k in ("primary", "parts", "curve")}
        summary[key] = dict(**means, ties=int(sum(sum(row["ties"]) for row in rows)),
                            max_error=max(row["max_error"] for row in rows))
        print(f'{key:<24} {100*means["primary"]:5.2f}', np.round(np.array(means["parts"])*100,2))
    return tables, summary


def report(raw, out):
    tables, summary = collect(raw, SEEDS, INPUTS, RATES)
    adaptive = tables["coincidence.adaptive"]
    comparisons = dict(local=contrast(adaptive, tables["coincidence.native"]),
                       pairs=contrast(adaptive, tables["duplicate.adaptive"]))
    print(comparisons)
    save(out/"seeds.json", tables)
    save(out/"report.json", dict(groups=GROUPS, times=TIMES, comparisons=comparisons, summary=summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    report(args.raw, args.out)
