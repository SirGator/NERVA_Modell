"""Persist the learning state, continue on a different font, and independently audit."""

import argparse
from pathlib import Path
import numpy as np
from .model import compare, features, learn, quantize, signals, SOURCES
from .stimuli import ALPHABET, plan, read, require, write

ALPHA = {"population": 1.0, "receptors": 100.0}
STAGES = (1, 2, 4, 8)
ARMS = ("retain", "reset", "only")


def samples(folder, policy, source, part):
    spec = read(folder / "plan.json")
    require(spec == plan(part) and not spec["tasks"], "wrong lesson")
    y = np.array([ALPHABET.index(frame[0]) for frame in spec["frames"]])
    raw = signals(folder / "observed.jsonl")
    x = features(raw[:, SOURCES.index(source)], spec["n"], source, policy[source]["curve"])
    require(len(x) == len(y), "partial lesson")
    return x, y


def persist(path, state):
    with path.open("xb") as f:
        np.savez(f, **state)


def prepare(original, policy, out):
    state = {}
    policy = read(policy)
    for source in SOURCES:
        x, y = samples(original, policy, source, "fit")
        w, p = learn(x, y, ALPHA[source])
        weights, _ = quantize(w)
        require(weights.tolist() == policy[source]["weights"], "different initial reader")
        state[source + "_w"], state[source + "_p"] = w, p
    persist(out, state)


def adapt(prior, lesson, policy, out):
    # No access to examples of the original font is needed in this phase.
    base = read(policy)
    candidates = {f"{arm}{k}": dict(version=1) for arm in ARMS for k in STAGES}
    final = {}
    with np.load(prior, allow_pickle=False) as history:
        for source in SOURCES:
            x, y = samples(lesson, base, source, "lesson")
            a = ALPHA[source]
            old_w, old_p = history[source + "_w"], history[source + "_p"]
            require(
                quantize(old_w)[0].tolist() == base[source]["weights"],
                "incompatible initial weights",
            )
            conditions = {
                "retain": (old_w, old_p),
                "reset": (old_w, np.eye(len(old_p)) / a),
                "only": None,
            }
            for arm, state in conditions.items():
                start = 0
                for k in STAGES:
                    stop = 34 * k
                    w, p = state = learn(x[start:stop], y[start:stop], a, state)
                    start = stop
                    weights, _ = quantize(w)
                    candidates[f"{arm}{k}"][source] = {**base[source], "weights": weights.tolist()}
                require(start == len(x), "incomplete update")
                if arm == "retain":
                    final[source + "_w"], final[source + "_p"] = w, p
    persist(out / "continued.npz", final)
    write(out / "policy.json", candidates["retain8"])
    write(out / "alternatives.json", dict(initial=base, **candidates))


def verify(original, lesson, folder):
    current = read(folder / "policy.json")
    with np.load(folder / "continued.npz", allow_pickle=False) as archive:
        for source in SOURCES:
            x, y = samples(original, current, source, "fit")
            extra, labels = samples(lesson, current, source, "lesson")
            w = archive[source + "_w"]
            error = compare(w, np.vstack([x, extra]), np.r_[y, labels], ALPHA[source])
            require(
                quantize(w)[0].tolist() == current[source]["weights"], "different exported reader"
            )
            print(source, len(x), len(extra), "maximum error", error, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for fn, names in (
        (prepare, "original policy out"),
        (adapt, "prior lesson policy out"),
        (verify, "original lesson folder"),
    ):
        sub = subs.add_parser(fn.__name__)
        for name in names.split():
            sub.add_argument(name, type=Path)
    opt = vars(parser.parse_args())
    {"prepare": prepare, "adapt": adapt, "verify": verify}[opt.pop("action")](**opt)
