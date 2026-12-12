"""Measure the sufficient retention bound on matched, frozen E2b and E4 inputs."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess

from observatory import journal
from .audit import require, winner
from .margin import projection, response
from .run import BINARY, KEYS


def losses(active, old, new):
    # Every active source contributes at most once. Absent connections have weight zero.
    return [sum((max(0, p.get(i, 0) - q.get(i, 0)) for i in active), Fraction())
            for p, q in zip(old, new, strict=True)]


def bounds(active, old, new, before, after, target, epsilon):
    decrease = losses(active, old, new)
    increase = losses(active, new, old)
    lower, observed = [], []
    for q in range(len(before)):
        if q == target:
            continue
        lead = before[target] - before[q]
        lower.append(lead - decrease[target] - increase[q] - 2*epsilon)
        observed.append(after[target] - after[q])
        require(lower[-1] <= observed[-1], "retention bound violated")
    return min(lower), min(observed)


def inspect(parent, folder, binary=BINARY):
    meta, previous = [json.loads((p / "meta.json").read_text()) for p in (folder, parent)]
    require(previous.get("noise") and meta.get("adapt") and previous.get("completed") and meta.get("completed")
            and previous["layout"] == meta["layout"] and meta["binary"] == previous["binary"]
            and meta["parent_journal"] == previous["hashes"]["journal.jsonl"], "wrong parent")
    for p, record in ((folder, meta), (parent, previous)):
        require(journal.fingerprint(p / "journal.jsonl") == record["hashes"]["journal.jsonl"], "changed record")

    def snapshot(file, field, step):
        path = folder / file
        require(journal.fingerprint(path) == meta[field], "changed snapshot")
        data = json.loads(subprocess.check_output([binary, "--inspect", path]))
        require(data["next"] == step*50000+1, "wrong boundary")
        return projection(data)

    old = snapshot("trained.nvm", "initial", 624)
    new = snapshot("adapted.nvm", "checkpoint", 832)
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    matches = []
    errors = [Fraction(), Fraction()]
    outputs = {}
    for j, (path, phase, weights) in enumerate(((parent, "shift", old), (folder, "retention", new))):
        outputs[j] = {}
        for r in journal.entries(path):
            if r["phase"] != phase:
                continue
            active, exact, measured = response(r["net"], weights, True)
            require(min(measured) >= 0 and winner(measured) == r["port"], "inconsistent output")
            errors[j] = max(errors[j], *(abs(x-y) for x, y in zip(exact, measured, strict=True)))
            key = r["expected"]
            require(key not in outputs[j], "duplicate probe")
            outputs[j][key] = active, measured
        require(sorted(outputs[j]) == list(KEYS), "missing probe")
    for key in KEYS:
        active, before = outputs[0][key]
        current, after = outputs[1][key]
        target = table.index(key)
        require(active == current and winner(before) == target, "unmatched stimulus or old failure")
        lower, observed = bounds(active, old, new, before, after, target, sum(errors))
        matches.append((lower, observed))
    return dict(seed=meta["seed"], inspector=journal.fingerprint(binary),
                edges=[sum(map(len, w)) for w in (old, new)], errors=list(map(float, errors)),
                sufficient=sum(x > 0 for x, _ in matches), retained=sum(y > 0 for _, y in matches),
                min_bound=float(min(x for x, _ in matches)), min_lead=float(min(y for _, y in matches)),
                uncovered="".join(k for k, (x, _) in zip(KEYS, matches) if x <= 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(inspect(args.parent, args.folder, args.binary.resolve())))
