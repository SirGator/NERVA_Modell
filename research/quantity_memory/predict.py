"""Run neural competition on the frozen candidate lists and retain the evidence."""

import argparse
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, signature, save, read
from event_memory.network import load_net
from revision_memory.passages import extract
from response_memory.verify import scaled
from .candidates import Context, OPS, parse, render, BASE
from .corpus import EXAMS, questions, fingerprint
from .spans import tips

READ = (0, 1)
CALC = (3, 4, 5, 6, 7)
NUM = (2, *CALC, 8)
GROUNDED = (*READ, 2, *CALC)


def pieces(q, sites):
    return [extract(q, span) for span in sites]


def evaluate(q, op, source):
    evidence = pieces(q, source)
    if op in READ:
        check(len(source) == 1, "one literal span expected")
        return evidence[0]
    if op == 3:
        return str(len(source))
    values = [parse(s) for s in evidence]
    if op == 4:
        return render(sum(values))
    if op in (5, 6):
        a, b = values
        return render(a + b if op == 5 else abs(a - b))
    check(op in (2, 7), "no grounded operation")
    (v,) = values
    return render(v if op == 2 else 100 * BASE - v)


def winner(row, ops=range(len(OPS))):
    return max((p for p in row["best"] if p["op"] in ops), key=lambda p: (p["score"], -p["index"]))


def evaluate_row(q, case, offers, volts, full):
    check(
        len(volts) == len(case["cues"]) and all(len(v) == len(OPS) for v in volts), "bad voltages"
    )
    levels = [[scaled(v) for v in s] for s in volts]
    best = {}
    sequence = []
    for i, ((k, a, b, c), (text, sites)) in enumerate(zip(case["paths"], offers, strict=True)):
        parts = [levels[0][k], levels[a][k]]
        if b:
            parts.append(levels[b][k])
        if c:
            parts.append(levels[c][k])
        value = sum(parts)
        if k not in best or value > best[k]["score"]:
            best[k] = dict(op=k, index=i, score=value, parts=parts, answer=text, sites=sites)
        if full:
            sequence.append([k, text, value])
    for k, item in best.items():
        check(k == 8 or item["answer"] == evaluate(q, k, item["sites"]), "inconsistent computation")
    row = dict(best=list(best.values()), digest=signature(case))
    if full:
        row["sequence"] = sequence
    row["choice"] = winner(row)["index"]
    return row


def predict(binary, model, x, a, b, full=True):
    check(model["task"] in ("latent", "fixed"), "wrong learned selector")
    result = []
    inputs = list(zip(x, a, b, strict=True))
    for i in range(0, len(inputs), 1600):
        batch = inputs[i : i + 1600]
        cases, options = zip(*(Context(*v).build() for v in batch), strict=True)
        request = dict(op="quantity", phase="predict", state=model["state"], cases=cases)
        (reply,) = call(binary, "allocate", [request])
        for (q, _, _), case, offers, volts in zip(batch, cases, options, reply, strict=True):
            result.append(evaluate_row(q, case, offers, volts, full))
    return result


def same_id(x, rows):
    first = {}
    return [first.setdefault(q["uid"], r) for q, r in zip(x, rows, strict=True)]


def run(binary, data, original, adapted, net, mode, part, out):
    x = questions(data, part)
    a = tips(adapted, part, "adapted", x)
    b = tips(original, part, "original", x)
    model = load_net(net, mode)
    result = predict(binary, model, x, a, b, full=mode == "latent")
    for q, r, f, g in zip(x, result, a, b, strict=True):
        r["adapted"] = extract(q, f["spans"][0])
        r["original"] = extract(q, g["spans"][0])
    rows = same_id(x, result)
    doc = dict(digest=fingerprint(x), readers=signature([a, b]), model=signature(model), rows=rows)
    save(out / (part + "_" + mode + ".json.gz"), doc)
    print(part, mode, len(x), sum(len(r["best"]) for r in rows), flush=True)


def restore(root, part, mode, x):
    doc = read(root / (part + "_" + mode + ".json.gz"))
    check(doc["digest"] == fingerprint(x) and len(doc["rows"]) == len(x), "different inputs")
    rows = doc["rows"]
    check(rows == same_id(x, rows), "duplicate ID has two answers")
    for q, r in zip(x, rows, strict=True):
        check(winner(r)["index"] == r["choice"], "different choice")
        for p in r["best"]:
            k = p["op"]
            check(sum(p["parts"]) == p["score"], "wrong score")
            check(k == 8 or evaluate(q, k, p["sites"]) == p["answer"], "wrong computation")
        if mode == "latent":
            top = {}
            for i, (k, text, value) in enumerate(r["sequence"]):
                if k not in top or value > top[k][2]:
                    top[k] = (i, text, value)
            check(
                top == {v["op"]: (v["index"], v["answer"], v["score"]) for v in r["best"]},
                "wrong operation winner",
            )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "original", "adapted", "net"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=("latent", "fixed"))
    p.add_argument("part", choices=EXAMS)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
