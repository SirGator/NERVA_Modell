"""Train the first native readout only on the initial article fold."""

import argparse
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, signature, save
from event_memory.network import batch, fit, save_net, load_net
from .passages import questions, answers, train_span
from .prior import proposal


def train(binary, data, out):
    x = questions(data, "initial")
    y = answers(data, "initial", x)
    items = []
    spans = []
    for q, r in zip(x, y, strict=True):
        t = train_span(q, r)
        if t:
            spans.append(t)
            items.append(q)
    print("lessons", len(items), "of", sum(v["present"] for v in y), flush=True)
    net = fit(binary, batch(items), "extract", 262144, spans, epochs=2)
    save_net(out, "extract", net)


def suggest(binary, net, x):
    check(net["task"] == "extract", "wrong passage network")
    result = []
    for i in range(0, len(x), 3600):
        rows = x[i : i + 3600]
        request = dict(
            op="events",
            phase="predict",
            task="extract",
            state=net["state"],
            batch=batch(rows),
            details=True,
        )
        (replies,) = call(binary, "allocate", [request])
        for q, r in zip(rows, replies, strict=True):
            check(len(q["tokens"]) == len(r["volts"]), "bad extraction")
            result.append(proposal(r, None, 0))
    return result


def predict(binary, data, model, part, out):
    net = load_net(model, "extract")
    x = questions(data, part)
    tips = suggest(binary, net, x)
    save(
        out / (part + "_tips.json.gz"),
        dict(digest=signature([q["key"] for q in x]), net=signature(net), tips=tips),
    )
    print(part, len(x), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((train, "binary data out"), (predict, "binary data model part out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
