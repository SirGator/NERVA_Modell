"""Separate direct transfer from additional training on free questions."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from response_memory.reference import DIGEST
from .pairs import inputs, labels
from .network import reply, load_net
from .groups import Gates
from .bridge import assign
from .assessment import metrics, compare
from .free import BRANCHES
from .compare import compare as text_score
from .reference import OPTIONS, verify, open_sample

MODES = ("grounded", "form", "bridge", *BRANCHES)


def predictions(binary, data, store, groups, model, form, bridge, out, part, models):
    x = inputs(data, part)
    report = read(store / (part + "_routes.json.gz"))
    check(report["digest"] == signature(x), "wrong test")
    p = report["positions"]
    gates = read(groups / "gates.json.gz")
    index, known = Gates(gates).route(x)
    index["bridge"] = assign(binary, read(bridge / "bridge.json.gz"), gates, x)
    result = {}
    nets = {}
    for mode, path in (("grounded", model), ("form", form), ("bridge", model)):
        net = load_net(path, "answer")
        check(net["mode"] == ("form" if mode == "form" else "grounded"), "wrong transfer model")
        nets[mode] = signature(net)
        result[mode] = [r["span"] for r in reply(binary, net, x, p, index[mode])]
    for k, path in zip(BRANCHES, models, strict=True):
        doc = read(path / (part + "_free.json.gz"))
        net = load_net(path, "answer")
        check(
            doc["digest"] == signature(x) and doc["net"] == signature(net) and net["mode"] == k,
            "wrong specialist",
        )
        nets[k] = doc["net"]
        result[k] = doc["spans"]
    save(
        out / (part + "_all.json.gz"),
        dict(digest=signature(x), pred=result, known=known, nets=nets),
    )
    print("sealed", part, flush=True)


def grade(data, path, part):
    doc = read(path / (part + "_all.json.gz"))
    x = inputs(data, part)
    check(doc["digest"] == signature(x), "different inputs")
    y = labels(data, part, "targets")
    result = {}
    for k, spans in doc["pred"].items():
        result[k] = metrics(spans, y, range(len(x)))
        result[k]["novel"] = metrics(spans, y, [i for i, v in enumerate(doc["known"]) if not v])
        print(part, k, result[k], flush=True)
    return x, y, doc, result


def select(data, path, out):
    _, _, doc, stats = grade(data, path, "dev")
    k = max(MODES, key=lambda k: stats[k]["hit"])
    write(out / "policy.json", dict(choice=k, stats=stats, nets=doc["nets"]))
    print(k, flush=True)


def assess(data, path, policy, out):
    chosen = load(policy / "policy.json")
    k = chosen["choice"]
    check(k == max(MODES, key=lambda t: chosen["stats"][t]["hit"]), "bad choice")
    x, y, doc, stats = grade(data, path, "test")
    check(chosen["nets"] == doc["nets"], "changes after development")
    hits = {t: [a == b for a, b in zip(rows, y, strict=True)] for t, rows in doc["pred"].items()}
    report = dict(
        choice=k,
        stats=stats,
        contrasts={t: compare(hits[k], other, x) for t, other in hits.items()},
    )
    write(out / "free.json", report)


def control(data, path, policy, external, out):
    chosen = load(policy / "policy.json")
    x = inputs(data, "test")
    q = open_sample(data)
    y = labels(data, "test", "targets")
    doc = read(path / "test_all.json.gz")
    check(chosen["nets"] == doc["nets"] and doc["digest"] == signature(x), "reader changed")
    info = load(external / "settings.json")
    check(
        info["items"] == signature(q) and info["digest"] == DIGEST and info["options"] == OPTIONS,
        "reference changed",
    )
    reference = [verify(item, load(external / f"{i:04d}.json")) for i, item in enumerate(q)]
    check(reference == load(external / "qwen.json"), "reference mismatch")
    index = {r["key"]: i for i, r in enumerate(x)}
    ids = [index[r["key"]] for r in q]

    def materialize(spans):
        return [" ".join(x[j]["tokens"][slice(*spans[j])]) for j in ids]

    truth = materialize(y)
    result = {}
    for k, guesses in (("nerva", materialize(doc["pred"][chosen["choice"]])), ("qwen", reference)):
        rows = [text_score(a, b) for a, b in zip(guesses, truth, strict=True)]
        result[k] = dict(
            n=len(rows),
            raw=sum(m["raw"] for m in rows),
            exact=sum(m["match"] for m in rows),
            f1=sum(m["f1"] for m in rows) / len(rows),
        )
    print(result, flush=True)
    write(out / "free_control.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predictions, "binary data store groups model form bridge out part"),
        (select, "data path out"),
        (assess, "data path policy out"),
        (control, "data path policy external out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
        if fn == predictions:
            cmd.add_argument("models", type=Path, nargs=len(BRANCHES))
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
