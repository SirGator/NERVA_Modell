"""H128. Paired first actions, shared relabelling and submission review after recording."""
import argparse
from collections import Counter
from itertools import permutations
import os
from pathlib import Path

from observatory import journal
from .audit import require
from .binding_audit import TEST, TRAIN
from .terminal_audit import PORTS, read


def initial(trial):
    return next((k for k in trial["slots"] if k is not None), None)


def contrast(pairs):
    """The same two distinct labels apply to every recording, including controls."""
    require(set(pairs) == set(TRAIN) and all(len(p) == 2 and all(
        k is None or k in PORTS for k in p) for p in pairs.values()), "invalid pair")
    effects = {}
    for arm, (content, location) in pairs.items():
        effects[arm] = Counter([content])
        effects[arm].subtract([location])

    def score(l, p):
        s = {a: effects[a][l]-effects[a][p] for a in TRAIN}
        return s, s["aligned"]-s["crossed"]-s["fixed"]+s["fixed_cross"]

    values, d = score("l", "p")
    dist = Counter(score(a, b)[1] for a, b in permutations(PORTS, 2))
    require(sum(dist.values()) == 812 and all(-8 <= k <= 8 and dist[-k] == v for k, v in dist.items()),
            "asymmetric or incomplete reference")
    return dict(first=pairs, S=values, D=d, histogram=dict(sorted(dist.items())),
                absolute_at_least=sum(v for k, v in dist.items() if abs(k) >= abs(d)), total=812)


def describe(trials):
    """An unordered multiset test is only necessary for a literal command."""
    taps = Counter(t for g in trials for t in g["taps"])
    lines = []
    for g in trials:
        require([k for k in g["slots"] if k is not None] == g["taps"] and
                g["taps"].count("ret") == len(g["submissions"]), "keystroke mismatch")
        lines.extend(dict(task=g["task"], episode=g["episode"], candidate=s["i"] in g["candidate_lines"], **s)
                     for s in g["submissions"])
    return dict(trials=len(trials), first=[initial(g) for g in trials], taps=sum(taps.values()),
                keys=dict(taps), distinct=len(taps), first_correct=sum(g["first"] for g in trials),
                max_prefix=max(g["prefix"] for g in trials), strict=sum(g["primary"] for g in trials),
                unordered=sum(Counter(g["target"]) <= Counter(g["taps"]) for g in trials),
                submissions=lines)


def analyze(root):
    data = {}
    for phase, names in (("train", TRAIN), ("tests", TEST)):
        folder = root/phase
        quick, full = (read(folder/f"audit{suffix}.json") for suffix in ("-quick", ""))
        require(quick["replayed"] is False and full["replayed"] is True and
                {**quick, "replayed": True, "peak": full["peak"]} == full, "audit disagreement")
        require(full["protocol"] == "H128" and full["role"] == phase and
                full["manifest_sha256"] == journal.fingerprint(folder/"meta.json") and
                set(full["arms"]) == set(names), "study provenance")
        data[phase] = full
    train, tests = data["train"]["arms"], data["tests"]["arms"]
    require(all([g["task"] for g in t["trials"]] == [8, 9, 10, 11] for t in tests.values()),
            "test order")
    comparisons = {}
    for n in (8, 16):
        for j, verb in ((0, "Show"), (2, "Give")):
            pairs = {a: [initial(g) for g in tests[a+str(n)]["trials"][j:j+2]] for a in TRAIN}
            comparisons[f"{verb}{n}"] = contrast(pairs)
    baseline = tests["start"]["trials"]
    reference = read(root.parent/"H124/tests/audit.json")
    require(reference["protocol"] == "H124" and reference["replayed"] is True, "parent audit")
    old = reference["arms"]["fast"]["trials"][-2:]
    require(all((g["task"], g["slots"][:8]) == (h["task"], h["slots"])
                for g, h in zip(baseline[:2], old, strict=True)), "H124 fast choices")
    return dict(protocol="H128", manifests={k: v["manifest_sha256"] for k, v in data.items()},
                parent_choices_checked=16, comparisons=comparisons,
                train={a: [describe(t["trials"][i:i+8]) for i in (0, 8)] for a, t in train.items()},
                tests={a: describe(t["trials"]) for a, t in tests.items()})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    result = analyze(args.archive.resolve())
    journal.store(args.archive/"score.json", result)
    for name, row in result["comparisons"].items():
        print(name, row)
