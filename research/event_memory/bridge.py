"""Learn to retrieve induced groups by parts of a question, including unseen patterns."""

import argparse
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from .pairs import inputs, labels
from .network import load_net, reply
from .groups import Gates, pattern
from .assessment import metrics, compare


def fragments(s):
    out = {("bias",), ("len", len(s))}
    for j, w in enumerate(s):
        out.update((("word", w), ("before", j, w), ("after", len(s) - j, w), ("first", s[0], j, w)))
        if j > 0:
            out.add(("pair", s[j - 1], w))
        if j > 1:
            out.add(("triple", s[j - 2], s[j - 1], w))
    return list(map(repr, out))


def row(vocab, s):
    return sorted(vocab[t] for t in fragments(s) if t in vocab)


def learn(binary, groups, out):
    info = read(groups / "gates.json.gz")
    check(signature(info) == load(groups / "gates.json")["digest"], "codes changed")
    shapes = list(map(tuple, info["shapes"]))
    vocab = sorted({t for s in shapes for t in fragments(s)})
    lookup = {w: i for i, w in enumerate(vocab)}
    lessons = []
    for s, k, n in zip(shapes, info["index"]["grounded"], info["counts"], strict=True):
        lessons.extend([[row(lookup, s), k]] * min(30, n))
    schedule = [
        sorted(range(len(lessons)), key=lambda i: signature([20030 + t, i])) for t in range(5)
    ]
    req = dict(
        op="fit",
        rule="margin",
        inputs=len(vocab),
        outputs=32,
        lessons=lessons,
        rounds=schedule,
        checkpoints=[],
        probes=[],
        save=True,
    )
    (answer,) = call(binary, "allocate", [req])
    net = dict(vocab=vocab, state=answer["state"], gates=signature(info), request=signature(req))
    save(out / "bridge.json.gz", net)
    write(
        out / "bridge.json",
        dict(digest=signature(net), lessons=len(lessons), updates=answer["updates"]),
    )
    print("bridge", len(vocab), len(lessons), answer["updates"], flush=True)


def assign(binary, net, bank, x):
    check(signature(bank) == net["gates"], "different codebook")
    gate = Gates(bank)
    pats = [pattern(q["question"], gate.vocab) for q in x]
    novel = list(dict.fromkeys(t for t in pats if t not in gate.lookup))
    vocab = {w: i for i, w in enumerate(net["vocab"])}
    if novel:
        probes = [row(vocab, s) for s in novel]
        (result,) = call(binary, "allocate", [dict(op="probe", state=net["state"], probes=probes)])
        new = {
            k: max(range(len(v)), key=v.__getitem__)
            for k, v in zip(novel, result["currents"], strict=True)
        }
    else:
        new = {}
    return [new[t] if t in new else gate.index["grounded"][gate.lookup[t]] for t in pats]


def apply(binary, groups, model, bank, loc, out, part):
    net = read(out / "bridge.json.gz")
    gates = read(groups / "gates.json.gz")
    x = inputs(bank, part)
    info = read(loc / (part + "_predicted.json.gz"))
    check(info["digest"] == signature(x), "wrong positions")
    pos = info["locations"]
    doc = read(groups / (part + "_codes.json.gz"))
    old = read(model / (part + "_answers.json.gz"))
    ids = [i for i, k in enumerate(doc["known"]) if not k]
    cases = [x[i] for i in ids]
    codes = assign(binary, net, gates, cases)
    answers = reply(binary, load_net(model, "answer"), cases, [pos[i] for i in ids], codes)
    pred = [r["span"] for r in answers]
    baseline = [old["auto"][i]["span"] for i in ids]
    save(out / (part + "_new.json.gz"), dict(ids=ids, codes=codes, spans=pred))
    y = labels(bank, part, "targets")
    truth = [y[i] for i in ids]
    sample = list(range(len(ids)))
    return dict(
        original=metrics(baseline, truth, sample),
        bridge=metrics(pred, truth, sample),
        contrast=compare(
            [p == z for p, z in zip(pred, truth, strict=True)],
            [p == z for p, z in zip(baseline, truth, strict=True)],
            cases,
        ),
    )


def run(binary, groups, model, bank, loc, out):
    learn(binary, groups, out)
    reports = {}
    for part in ("dev", "test", "gs"):
        reports[part] = apply(binary, groups, model, bank, loc, out, part)
        print(part, reports[part], flush=True)
    write(out / "extra.json", reports)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "groups", "model", "bank", "loc", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
