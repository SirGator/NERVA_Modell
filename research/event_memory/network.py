"""Online margin corrections on native NERVA contacts. Two separate readouts."""

import argparse
from pathlib import Path
import re
from time import perf_counter
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from .pairs import inputs, labels

WIDTH = 131072
EPOCHS = 3


def words(text):
    return re.findall(r"\w+(?:['’]\w+)*|[^\s\w]", text)


def batch(items, positions=None, codes=None):
    n = len(items)
    check(
        positions is None
        and codes is None
        or positions is not None
        and codes is not None
        and len(positions) == len(codes) == n,
        "incomplete event hints",
    )
    vocab = {}
    rows = {}
    queries = []

    def convert(tokens):
        return tuple(vocab.setdefault(w, len(vocab)) for w in tokens)

    for i, q in enumerate(items):
        ids = convert(q["tokens"])
        loc = None if positions is None else positions[i]
        queries.append(
            dict(
                sentence=rows.setdefault(ids, len(rows)),
                question=convert(words(q["question"])),
                anchor=loc,
                group=0 if codes is None else codes[i],
            )
        )
    return dict(words=list(vocab), sentences=list(rows), queries=queries)


def fit(binary, rows, task, width, ys, epochs=EPOCHS):
    request = dict(
        op="events", phase="train", task=task, width=width, batch=rows, targets=ys, epochs=epochs
    )
    t = perf_counter()
    print("fit", task, width, len(rows["queries"]), len(rows["words"]), flush=True)
    (answer,) = call(binary, "allocate", [request])
    check(answer["state"]["outputs"] == 3 and len(answer["state"]["rows"]) == width, "shape")
    print(round(perf_counter() - t, 2), answer["stats"], flush=True)
    return dict(task=task, width=width, course=signature(request), **answer)


def save_net(out, name, net):
    save(out / (name + ".json.gz"), net)
    write(
        out / (name + ".json"),
        dict(
            digest=signature(net),
            task=net["task"],
            course=net["course"],
            width=net["width"],
            contacts=sum(len(row) for row in net["state"]["rows"]),
            stats=net["stats"],
        ),
    )


def load_net(folder, name):
    net = read(folder / (name + ".json.gz"))
    check(load(folder / (name + ".json"))["digest"] == signature(net), "net changed")
    return net


def reply(binary, net, items, p=None, codes=None, details=False):
    check((net["task"] == "locate") == (p is None), "wrong readout")
    request = dict(
        op="events",
        phase="predict",
        task=net["task"],
        state=net["state"],
        batch=batch(items, p, codes),
        details=details,
    )
    (results,) = call(binary, "allocate", [request])
    for q, r in zip(items, results, strict=True):
        a, b = r["span"]
        check(
            0 <= a < b <= len(q["tokens"]) and (r["gap"] is None or r["gap"] >= -1e-8),
            "invalid output",
        )
        if net["task"] == "locate":
            check(a + 1 == b, "multiple pivots")
    return results


def locate(binary, data, out):
    x = inputs(data, "train")
    y = labels(data, "train", "locations")
    net = fit(binary, batch(x), "locate", WIDTH, [[j, j + 1] for j in y])
    save_net(out, "locate", net)


def find(binary, data, stored, part, out):
    x = inputs(data, part)
    net = load_net(stored, "locate")
    rows = reply(binary, net, x)
    positions = [r["span"][0] for r in rows]
    save(
        out / (part + "_predicted.json.gz"),
        dict(digest=signature(x), net=signature(net), locations=positions),
    )
    print(part, len(rows), flush=True)


def predicted(folder, part, x):
    r = read(folder / (part + "_predicted.json.gz"))
    check(
        r["digest"] == signature(x)
        and len(r["locations"]) == len(x)
        and r["net"] == load(folder / "locate.json")["digest"],
        "predicted event positions changed",
    )
    return r["locations"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((locate, "binary data out"), (find, "binary data stored part out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
