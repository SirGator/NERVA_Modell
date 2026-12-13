"""Adapt to QAMR with a frozen position detector and separate answer weights."""

import argparse
from pathlib import Path
from capability_lab.experiment import save, read, signature, check
from corroboration.evaluate import write, read as load
from .pairs import inputs, labels
from .groups import fit as induce, Gates
from .network import fit, batch, load_net, save_net, reply, WIDTH

BRANCHES = ("plain", "group", "echo", "combined")


def prepare(binary, loc, data, out):
    base = load_net(loc, "locate")
    for part in ("train", "dev", "test"):
        x = inputs(data, part)
        p = [r["span"][0] for r in reply(binary, base, x)]
        if part == "train":
            net = induce(x, p, labels(data, part, "targets"))
            save(out / "gates.json.gz", net)
            gates = Gates(net)
            print("patterns", len(net["shapes"]), flush=True)
        codes, known = gates.route(x)
        save(
            out / (part + "_routes.json.gz"),
            dict(
                digest=signature(x),
                net=signature(net),
                locate=signature(base),
                positions=p,
                codes=codes["grounded"],
                known=known,
            ),
        )
        print(part, len(x), sum(known), flush=True)
    write(out / "gates.json", dict(digest=signature(net), locate=signature(base)))


def features(x, part, store, name):
    report = read(store / (part + "_routes.json.gz"))
    manifest = load(store / "gates.json")
    check(
        report["digest"] == signature(x)
        and report["locate"] == manifest["locate"]
        and report["net"] == manifest["digest"],
        "different course",
    )
    return report["positions"], report["codes"] if name in ("group", "combined") else [0] * len(x)


def train(binary, data, store, name, out):
    x = inputs(data, "train")
    y = labels(data, "train", "targets")
    task = "link" if name in ("echo", "combined") else "read"
    net = fit(binary, batch(x, *features(x, "train", store, name)), task, WIDTH, y)
    net["mode"] = name
    save_net(out, "answer", net)


def predict(binary, data, store, model, part, out):
    x = inputs(data, part)
    net = load_net(model, "answer")
    p, c = features(x, part, store, net["mode"])
    rows = reply(binary, net, x, p, c)
    save(
        out / (part + "_free.json.gz"),
        dict(net=signature(net), digest=signature(x), spans=[r["span"] for r in rows]),
    )
    print(net["mode"], part, len(rows), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (prepare, "binary loc data out"),
        (train, "binary data store name out"),
        (predict, "binary data store model part out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            if k in ("name", "part"):
                cmd.add_argument(k, choices=BRANCHES if k == "name" else ("dev", "test"))
            else:
                cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
