"""Learn forms, write development alternatives and seal the chosen output before scoring."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from .corpus import goals, SOURCES
from .order import MODES, structure
from .phrases import KINDS, learn, Speaker


def forms(base, out):
    inputs = read(base / "train.json.gz")
    bank = learn(inputs)
    save(out / "words.json.gz", bank)
    stats = dict(
        inputs=signature(inputs),
        digest=signature(bank),
        usable=bank["usable"],
        seen=len(bank["seen"]),
        form=len(bank["whole"]),
        edges=len(bank["edges"]),
    )
    print(stats, flush=True)
    write(out / "forms.json", stats)


def order_tables(part, items, static, history):
    data = {}
    fp = signature(items)
    for mode, root in zip(MODES, (static, history), strict=True):
        doc = read(root / (part + "_orders.json.gz"))
        check(
            doc["inputs"] == fp
            and doc["mode"] == mode
            and doc["net"] == load(root / "training.json")["net"],
            "order changed",
        )
        data[mode] = doc
    return data


def generate(items, tables, bank, selected=None):
    results = []
    speaker = Speaker(bank)
    for j, q in enumerate(items):
        f = q["frame"]
        s = structure(f)
        common = speaker.common(s)
        entry = dict(known=speaker.known(s), common=common)
        if selected is None:
            for mode in MODES:
                order = tables[mode]["rows"][j]["long"]
                entry[mode] = {kind: speaker.say(f, order, kind)["text"] for kind in KINDS}
        else:
            mode, kind = selected[f["source"]]
            order = tables[mode]["rows"][j]["long"]
            entry["outputs"] = dict(
                whole=speaker.say(f, common, "whole"),
                common=speaker.say(f, common, kind),
                pieces=speaker.say(f, order, "pieces"),
                hybrid=speaker.say(f, order, "hybrid"),
                sorted=speaker.say(f, list(range(len(order))), kind),
            )
            entry["choice"] = kind
        results.append(entry)
    return results


def predict(base, static, history, forms, part, out, policy=None):
    plans = read(base / (part + ".json.gz"))
    bank = read(forms / "words.json.gz")
    check(load(forms / "forms.json")["digest"] == signature(bank), "different grammar")
    tables = order_tables(part, plans, static, history)
    ids = {k: t["net"] for k, t in tables.items()}
    policy_id = None
    selected = None
    if part == "test":
        info = load(policy / "policy.json")
        check(info["nets"] == ids and info["words"] == signature(bank), "selection mismatch")
        selected = info["choices"]
        policy_id = signature(info)
    else:
        check(policy is None, "premature choice")
    replies = generate(plans, tables, bank, selected)
    save(
        out / (part + "_responses.json.gz"),
        dict(
            plans=signature(plans), nets=ids, words=signature(bank), policy=policy_id, rows=replies
        ),
    )
    print("responses", part, len(replies), flush=True)


def select(data, mtop, base, static, history, development, out):
    from sacrebleu.metrics import CHRF

    items = read(base / "eval.json.gz")
    doc = read(development / "eval_responses.json.gz")
    tab = order_tables("eval", items, static, history)
    check(
        doc["plans"] == signature(items) and doc["nets"] == {k: t["net"] for k, t in tab.items()},
        "inputs changed",
    )
    teachers = goals(data, mtop, "eval", items)
    report = dict(
        nets=doc["nets"], words=doc["words"], answers=signature(doc), choices={}, scores={}
    )
    for src in SOURCES:
        ids = [j for j, q in enumerate(items) if q["frame"]["source"] == src]
        multi = [j for j in ids if len(items[j]["frame"]["slots"]) >= 2]
        order = {
            m: sum(tab[m]["rows"][j]["long"] == teachers[j]["order"] for j in multi) for m in MODES
        }
        first = max(MODES, key=order.get)
        metric = CHRF()
        gold = [teachers[j]["text"] for j in ids]
        text = {
            kind: metric.corpus_score([doc["rows"][j][first][kind] for j in ids], [gold]).score
            for kind in KINDS
        }
        second = max(KINDS, key=text.get)
        report["scores"][src] = dict(n=len(ids), multi=len(multi), order=order, chrf=text)
        report["choices"][src] = [first, second]
        print(src, first, second, report["scores"][src])
    write(out / "policy.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (forms, "base out"),
        (predict, "base static history forms part out"),
        (select, "data mtop base static history development out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            if k == "part":
                cmd.add_argument(k, choices=("eval", "test"))
            else:
                cmd.add_argument(k, type=Path)
        if fn == predict:
            cmd.add_argument("--policy", type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
