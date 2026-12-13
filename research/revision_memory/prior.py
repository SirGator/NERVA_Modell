"""Export the frozen reader's own suggestions before consulting their labels."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, save, signature, check
from event_memory.ask import build
from event_memory.candidates import shortlist
from event_memory.trial import currents, score, SCALE
from event_memory.pairs import inputs


def proposal(r, p, c):
    spans = shortlist(r, 8)
    row = currents(r)
    values = [score(row, t) for t in spans]
    check(values == sorted(values, reverse=True) and spans[0] == r["span"], "order changed")
    return dict(spans=spans, gaps=[(values[0] - v) / SCALE for v in values], anchor=p, code=c)


def guess(model, x):
    result = []
    for j in range(0, len(x), 8000):
        batch = x[j : j + 8000]
        p = model.anchor(batch)
        c, known = model.route(batch)
        replies = model.query(batch, p, c, details=True)
        for r, v, k, f in zip(replies, p, c, known, strict=True):
            result.append(dict(**proposal(r, v, k), known=f))
    return result


def apart(x):
    return [int(signature([21001, q["group"]]), 16) % 5 == 0 for q in x]


def run(binary, root, out, name):
    free = name == "free"
    model = build(binary, root, free)
    path = root / ("free" if free else "data")
    for part in ["dev", "test"] if free else ["dev", "test", "gs"]:
        x = inputs(path, part)
        tips = guess(model, x)
        if free:
            reference = read(root / "transfer" / (part + "_all.json.gz"))["pred"][model.mode]
        else:
            reference = [
                r["span"] for r in read(root / model.mode / (part + "_answers.json.gz"))["auto"]
            ]
        check(reference == [r["spans"][0] for r in tips], "first choice changed")
        mask = apart(x) if part == "dev" else None
        save(out / (part + "_tips.json.gz"), dict(digest=signature(x), tips=tips, calibration=mask))
        print(part, len(x), sum(mask) if mask else "-", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "root", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("name", choices=("bank", "free"))
    run(**vars(p.parse_args()))
