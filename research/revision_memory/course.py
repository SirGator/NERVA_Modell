"""Train candidate ranking and answerability separately. No oracle insertions."""

import argparse
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write, read as load
from event_memory.network import batch, load_net, save_net
from event_memory.pairs import inputs, labels
from .passages import questions, answers, normalized, extract
from .prior import apart

RANKERS = ("order", "edges", "relation", "full")
SOURCES = ("bank", "free", "paragraph")


def parts(source):
    return dict(bank=["cal", "test", "gs"], free=["cal", "test"], paragraph=["cal", "test"])[source]


def digest(x):
    return signature([q["key"] for q in x])


def sets(source, root, folder, part, training=False):
    if source == "paragraph":
        x = questions(root, part)
        tips = read(folder / (part + "_tips.json.gz"))
        check(tips["digest"] == digest(x), "wrong paragraphs")
        rows = tips["tips"]
        y = answers(root, part, x) if training else None
    else:
        split = "dev" if part in ("second", "cal") else part
        x = inputs(root, split)
        doc = read(folder / (split + "_tips.json.gz"))
        check(doc["digest"] == signature(x), "wrong earlier questions")
        rows = doc["tips"]
        y = labels(root, split, "targets") if training else None
        if split == "dev":
            mask = apart(x)
            check(mask == doc["calibration"], "changed split")
            ids = [j for j, k in enumerate(mask) if k == (part == "cal")]
            x = [x[j] for j in ids]
            rows = [rows[j] for j in ids]
            if y is not None:
                y = [y[j] for j in ids]
    check(len(x) == len(rows), "wrong number of candidates")
    return x, rows, y


def correct(source, q, tips, y):
    if source != "paragraph":
        return [i for i, t in enumerate(tips["spans"]) if t == y]
    allowed = {normalized(a["text"]) for a in y["answers"]}
    return [i for i, t in enumerate(tips["spans"]) if normalized(extract(q, t)) in allowed]


def proposals(tips):
    return [{k: t[k] for k in ("spans", "gaps", "anchor", "code")} for t in tips]


def fit(binary, source, x, tips, targets, mode):
    if mode == "evidence":
        check(source == "paragraph", "no negative questions")
        truth = [[int(y["present"])] for y in targets]
    else:
        truth = [correct(source, q, t, y) for q, t, y in zip(x, tips, targets, strict=True)]
    ids = [i for i, a in enumerate(truth) if a]
    check(ids, "no lessons")
    width = 1024 if mode == "order" else 131072
    req = dict(
        op="review",
        phase="train",
        mode=mode,
        width=width,
        batch=batch([x[i] for i in ids]),
        tips=proposals([tips[i] for i in ids]),
        labels=[truth[i] for i in ids],
        epochs=4,
    )
    print(source, mode, "lessons", len(ids), "of", len(x), flush=True)
    (answer,) = call(binary, "allocate", [req])
    check(answer["state"]["outputs"] == 2 and len(answer["state"]["rows"]) == width, "shape")
    return dict(task=mode, source=source, width=width, course=signature(req), **answer)


def predict(binary, net, x, tips):
    req = dict(
        op="review",
        phase="predict",
        mode=net["task"],
        state=net["state"],
        batch=batch(x),
        tips=proposals(tips),
    )
    (rows,) = call(binary, "allocate", [req])
    for r, t in zip(rows, tips, strict=True):
        check(len(r) == (2 if net["task"] == "evidence" else len(t["spans"])), "bad review")
    return rows


def train(binary, source, root, folder, out):
    x, t, y = sets(source, root, folder, "second", True)
    check(x and y, "need labels")
    nets = {}
    for mode in (*RANKERS, *(["evidence"] if source == "paragraph" else [])):
        net = fit(binary, source, x, t, y, mode)
        save_net(out, mode, net)
        nets[mode] = signature(net)
    write(out / "models.json", dict(source=source, nets=nets, training=digest(x)))


def apply(binary, root, folder, model, part, out):
    meta = load(model / "models.json")
    source = meta["source"]
    check(part in parts(source), "unknown evaluation")
    x, t, _ = sets(source, root, folder, part)
    predictions = {}
    for name, h in meta["nets"].items():
        net = load_net(model, name)
        check(
            net["source"] == source and net["task"] == name and signature(net) == h, "wrong model"
        )
        predictions[name] = predict(binary, net, x, t)
        print(part, name, len(x), flush=True)
    save(
        out / (part + "_reviews.json.gz"),
        dict(digest=digest(x), tips=signature(t), models=meta, scores=predictions),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (train, "binary source root folder out"),
        (apply, "binary root folder model part out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k in ("part", "source") else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
